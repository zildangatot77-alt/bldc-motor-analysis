"""Safety and telemetry tests use only an in-memory transport, never physical hardware."""
from dataclasses import replace
import csv
import math
from queue import Empty, Queue
import time
from types import SimpleNamespace

import pytest

from backend.commands import CommandService
from backend.config import AppConfig, parse_esc_motor_map
from backend.controller import BenchState, LocalTestBench
from backend.interface import MavlinkTransport
from backend.safety import ActuationLease, CONFIRMATIONS, SafetyError, validate_endpoint


def msg(kind, system=1, component=1, **fields):
    return SimpleNamespace(get_type=lambda: kind, get_srcSystem=lambda: system,
                           get_srcComponent=lambda: component, **fields)


def heartbeat(**kwargs):
    return msg("HEARTBEAT", autopilot=3, type=2, base_mode=0, **kwargs)


def esc(rpm=1000, voltage=12.0, current=2.0, **kwargs):
    return msg("ESC_STATUS", index=0, rpm=[rpm] * 4, voltage=[voltage] * 4,
               current=[current] * 4, time_usec=1234, **kwargs)


class FakeTransport:
    def __init__(self):
        self.sent = []
        self.callback = None
        self.queue = Queue()
        self.closed = False

    def connect(self, endpoint, baud):
        return heartbeat()

    def request_version(self):
        pass

    def recv(self, timeout=0.1):
        try:
            return self.queue.get(timeout=timeout)
        except Empty:
            return None

    def motor_test(self, motor_id, throttle_pct, duration_s):
        self.sent.append((motor_id, throttle_pct, duration_s))
        if self.callback:
            self.callback(msg("COMMAND_ACK", command=209, result=0))

    def close(self):
        self.closed = True


@pytest.fixture
def config(tmp_path):
    return AppConfig(mode="local", hardware_enabled=True, sitl_qualified=True,
                     bind_address="127.0.0.1", log_directory=str(tmp_path), ack_timeout_s=0.02,
                     esc_motor_map=((0, 1), (1, 2), (2, 3), (3, 4)))


@pytest.fixture(autouse=True)
def isolated_actuation_lease(monkeypatch):
    # Each test is a separate simulated process; production controllers share the singleton.
    monkeypatch.setattr("backend.controller._ACTUATION_LEASE", ActuationLease())


@pytest.fixture
def confirmations():
    return dict.fromkeys(CONFIRMATIONS, True)


@pytest.fixture
def bench(config):
    now = [100.0]
    transport = FakeTransport()
    service = LocalTestBench(config, transport=transport, clock=lambda: now[0], start_worker=False)
    transport.callback = service._ingest
    service.connect("COM3")
    service._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=(4 << 24) | (5 << 16) | 255))
    service._ingest(esc())
    service._test_clock = now
    yield service
    service.disconnect()


@pytest.mark.parametrize("config", [AppConfig(), AppConfig(mode="local", hardware_enabled=True,
    sitl_qualified=True, bind_address="0.0.0.0"), AppConfig(mode="local", hardware_enabled=True,
    sitl_qualified=False, bind_address="127.0.0.1")])
def test_fail_closed_cloud_public_bind_and_unqualified_sitl(config, confirmations):
    service = LocalTestBench(config, transport=FakeTransport(), start_worker=False)
    with pytest.raises(SafetyError):
        service.start_test(confirmations=confirmations)
    assert service.transport.sent == []


@pytest.mark.parametrize("endpoint", ["udp:0.0.0.0:14550", "tcp:example.com:5760",
    "udpout:192.168.1.2:14550", "udp:127.0.0.1:70000", "COM0"])
def test_reject_remote_endpoints(endpoint):
    with pytest.raises(SafetyError):
        validate_endpoint(endpoint)


def test_cloud_connect_does_not_import_hardware():
    service = LocalTestBench(AppConfig())
    with pytest.raises(SafetyError, match="Cloud"):
        service.connect("COM3")


def test_optional_missing_pymavlink(config, monkeypatch):
    import builtins
    original_import = builtins.__import__
    def guarded_import(name, *args, **kwargs):
        if name == "pymavlink":
            raise ImportError("intentionally unavailable")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(SafetyError, match="belum terpasang"):
        MavlinkTransport(config).connect("COM3")


def test_missing_operator_checks_never_send(bench, confirmations):
    confirmations["propeller_removed"] = False
    with pytest.raises(SafetyError, match="propeller_removed"):
        bench.prepare(confirmations)
    assert bench.transport.sent == []


def test_disarmed_and_firmware_checks(bench, confirmations):
    bench._firmware = ""
    with pytest.raises(SafetyError, match="VERSION"):
        bench.prepare(confirmations)
    bench._firmware = "ArduPilot 4.5.0"
    bench._armed = True
    with pytest.raises(SafetyError, match="disarmed"):
        bench.prepare(confirmations)


@pytest.mark.parametrize("throttle,duration", [(40, 1), (-1, 1), (math.nan, 1), (5, 31), (5, 0)])
def test_bounded_commands(bench, confirmations, throttle, duration):
    bench.prepare(confirmations)
    with pytest.raises(SafetyError):
        bench.start_test(throttle_pct=throttle, duration_s=duration, confirmations=confirmations)
    assert bench.transport.sent == []


def test_stale_or_wrong_motor_telemetry_rejected(bench, confirmations):
    with pytest.raises(SafetyError, match="Telemetri"):
        bench.prepare(confirmations, motor_id=8)
    bench._test_clock[0] += 3.1
    with pytest.raises(SafetyError, match="Heartbeat"):
        bench.prepare(confirmations)


@pytest.mark.parametrize("invalid_rpm", [math.nan, math.inf, -1.0])
def test_invalid_rpm_never_passes_ready(bench, confirmations, invalid_rpm):
    bench._ingest(esc(rpm=invalid_rpm))
    with pytest.raises(SafetyError, match="invalid"):
        bench.prepare(confirmations)
    assert bench.transport.sent == []


def test_battery_fallback_keeps_both_measurement_sources(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench._ingest(msg("BATTERY_STATUS", id=0, voltages=[12000] + [65535] * 9, current_battery=250))
    bench._ingest(esc(voltage=math.nan, current=math.nan))
    row = bench.data_frame().iloc[0]
    assert row["voltage_v"] == 12.0
    assert row["current_a"] == 2.5
    assert row["voltage_source"] == row["current_source"]
    assert "BATTERY_STATUS[0]" in row["current_source"]
    assert "bukan arus ESC" in row["current_source"]


def test_no_implicit_esc_motor_association(config, confirmations):
    service = LocalTestBench(replace(config, esc_motor_map=()), transport=FakeTransport(), start_worker=False)
    service.connect("COM3")
    service._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
    service._ingest(esc())
    with pytest.raises(SafetyError, match="BLDC_ESC_MOTOR_MAP"):
        service.prepare(confirmations)
    assert service._esc == {}
    assert service.transport.sent == []
    service.disconnect()


@pytest.mark.parametrize("mapping", [((0, 1), (1, 1)), ((0, 1), (0, 3)), ((-1, 1),),
    ((64, 1),), ((0, 0),), ((0, 9),), ((0, 1, 2),)])
def test_esc_mapping_unique_sources_targets_and_bounds(mapping):
    with pytest.raises(ValueError):
        AppConfig(esc_motor_map=mapping)


def test_esc_map_parser_and_dict_normalization():
    assert parse_esc_motor_map(" 0:1, 1:3 ") == ((0, 1), (1, 3))
    assert parse_esc_motor_map("") == ()
    assert AppConfig(esc_motor_map={0: 3}).esc_motor_map == ((0, 3),)
    with pytest.raises(ValueError):
        parse_esc_motor_map("bad mapping")


@pytest.mark.parametrize("kind", ["ESC_STATUS", "ESC_TELEMETRY_1_TO_4"])
def test_explicit_esc_mapping_uses_motor_test_sequence(config, confirmations, kind):
    transport = FakeTransport()
    service = LocalTestBench(replace(config, esc_motor_map=((0, 3),)), transport=transport, start_worker=False)
    transport.callback = service._ingest
    service.connect("COM3")
    service._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
    message = esc()
    if kind != "ESC_STATUS":
        message = msg(kind, rpm=[1000, 2000, 3000, 4000], voltage=[1200] * 4, current=[200] * 4)
    service._ingest(message)
    assert set(service._esc) == {3}
    assert service._esc[3]["esc_index"] == 0
    assert service._esc[3]["rpm"] == 1000
    service.prepare(confirmations, motor_id=3)
    service.start_test(motor_id=3, confirmations=confirmations)
    service._ingest(message)
    assert transport.sent == [(3, 5.0, 3.0)]
    assert service.data_frame().iloc[0]["motor_id"] == 3
    assert service.data_frame().iloc[0]["esc_index"] == 0
    service.disconnect()


def test_unrelated_motor_packet_cannot_confirm_stop(config, confirmations):
    now = [100.0]
    transport = FakeTransport()
    service = LocalTestBench(replace(config, esc_motor_map=((0, 1), (4, 2))),
        transport=transport, clock=lambda: now[0], start_worker=False)
    transport.callback = service._ingest
    service.connect("COM3")
    service._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
    service._ingest(esc(rpm=0))
    service.prepare(confirmations)
    service.start_test(confirmations=confirmations)
    service._ingest(esc(rpm=0))
    service.request_stop()
    now[0] += 0.2
    service._ingest(msg("ESC_STATUS", index=4, rpm=[0] * 4, voltage=[12] * 4, current=[2] * 4, time_usec=9999))
    assert service.state == BenchState.STOPPING
    assert not service.snapshot()["stop_confirmed"]
    assert len(service.data_frame()) == 1
    service._ingest(esc(rpm=0))
    assert service.state == BenchState.COMPLETE
    service.disconnect()


def test_process_lease_rejects_overlapping_controllers_after_disconnect(bench, config, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench.disconnect()  # stop ACK without new selected RPM does not prove a physical stop
    transport = FakeTransport()
    other = LocalTestBench(config, transport=transport, start_worker=False)
    transport.callback = other._ingest
    other.connect("COM4")
    other._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
    other._ingest(esc())
    other.prepare(confirmations)
    with pytest.raises(SafetyError, match="Uji motor lain"):
        other.start_test(confirmations=confirmations)
    assert transport.sent == []
    other.disconnect()


def test_process_lease_survives_fault_and_expires_after_bounded_timeout():
    now = [10.0]
    lease = ActuationLease(clock=lambda: now[0])
    lease.acquire("one", 4.0)
    lease.release("different-controller")
    with pytest.raises(SafetyError):
        lease.acquire("two", 1.0)
    now[0] = 13.99
    with pytest.raises(SafetyError):
        lease.acquire("two", 1.0)
    now[0] = 14.01
    lease.acquire("two", 1.0)
    lease.release("two")
    lease.acquire("three", 1.0)


def test_old_session_cannot_send_stop_during_new_lease():
    now = [10.0]
    lease = ActuationLease(clock=lambda: now[0])
    lease.acquire("old-session", 1.0)
    now[0] = 11.1
    lease.acquire("new-session", 5.0)
    with pytest.raises(SafetyError, match="sesi lama"):
        lease.reserve_stop("old-session", 1.0)
    lease.reserve_stop("new-session", 1.0)


def test_stop_confirmed_releases_lease_for_another_controller(bench, config, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench.request_stop()
    bench._test_clock[0] += 0.2
    bench._ingest(esc(rpm=0))
    assert bench.state == BenchState.COMPLETE
    transport = FakeTransport()
    other = LocalTestBench(config, transport=transport, start_worker=False)
    transport.callback = other._ingest
    other.connect("COM4")
    other._ingest(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
    other._ingest(esc())
    other.prepare(confirmations)
    other.start_test(confirmations=confirmations)
    assert transport.sent == [(1, 5.0, 3.0)]
    other.disconnect()


def test_one_operator_action_one_bounded_command(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    assert bench.transport.sent == [(1, 5.0, 3.0)]
    assert bench.state == BenchState.RUNNING
    with pytest.raises(SafetyError):
        bench.start_test(confirmations=confirmations)
    assert len(bench.transport.sent) == 1


def test_manual_incremental_energy_csv_and_source_time(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench._ingest(esc(current=2.0))
    bench._test_clock[0] += 0.5
    bench._ingest(esc(current=4.0))
    # P endpoints 24W,48W and dt=.5 => E=18J.
    assert bench.snapshot()["energy_j"] == pytest.approx(18.0)
    assert bench.snapshot()["energy_wh"] == pytest.approx(18 / 3600)
    rows = bench.data_frame()
    assert len(rows) == 2
    assert rows["is_simulated"].eq(False).all()
    assert rows["telemetry_time_usec"].eq(1234).all()
    assert rows["voltage_source"].eq("ESC_STATUS").all()
    assert rows["current_source"].eq("ESC_STATUS").all()
    with open(bench.snapshot()["log_path"], encoding="utf-8") as handle:
        assert len(list(csv.DictReader(handle))) == 2


def test_wrong_ack_source_or_target_rejected(config):
    transport = FakeTransport()
    commands = CommandService(transport, config)
    transport.callback = lambda _: commands.accept_ack(msg("COMMAND_ACK", system=99, command=209, result=0))
    with pytest.raises(SafetyError, match="ACK"):
        commands.motor_test(1, 5, 3)
    assert len(transport.sent) == 1  # no command retry


def test_rejected_ack_faults_once(bench, confirmations):
    bench.prepare(confirmations)
    bench.transport.callback = lambda _: bench._ingest(msg("COMMAND_ACK", command=209, result=3))
    with pytest.raises(SafetyError, match="menolak"):
        bench.start_test(confirmations=confirmations)
    assert bench.state == BenchState.FAULT
    assert len(bench.transport.sent) == 1


def test_stop_ack_does_not_claim_physical_stop(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench.request_stop()
    assert bench.state == BenchState.STOPPING
    assert not bench.snapshot()["stop_confirmed"]
    assert bench.transport.sent[-1] == (1, 0.0, 0.0)
    bench._test_clock[0] += 0.2
    bench._ingest(esc(rpm=0))
    assert bench.state == BenchState.COMPLETE
    assert bench.snapshot()["stop_confirmed"]


def test_telemetry_dropout_fault_does_not_repeat_motor(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench._test_clock[0] += 2.1
    bench._tick()
    assert bench.state == BenchState.FAULT
    assert len(bench.transport.sent) == 1
    assert "belum terkonfirmasi" in bench.message


def test_invalid_rpm_during_running_faults_without_retry(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(confirmations=confirmations)
    bench._ingest(esc(rpm=math.nan))
    bench._tick()
    assert bench.state == BenchState.FAULT
    assert len(bench.transport.sent) == 1
    assert not bench.data_frame().iloc[-1]["valid_flag"]


def test_backend_watchdog_requests_stop_without_ui(bench, confirmations):
    bench.prepare(confirmations)
    bench.start_test(duration_s=0.5, confirmations=confirmations)
    bench._test_clock[0] += 0.6
    bench._ingest(esc())
    bench._tick()
    deadline = time.monotonic() + 1
    while len(bench.transport.sent) < 2 and time.monotonic() < deadline:
        time.sleep(0.001)
    assert bench.transport.sent == [(1, 5.0, 0.5), (1, 0.0, 0.0)]


def test_background_worker_records_without_ui_refresh(config, confirmations):
    transport = FakeTransport()
    service = LocalTestBench(config, transport=transport)
    transport.callback = service._ingest
    service.connect("udpin:127.0.0.1:14551")
    try:
        transport.queue.put(msg("AUTOPILOT_VERSION", flight_sw_version=4 << 24))
        transport.queue.put(esc())
        deadline = time.monotonic() + 1
        while not service._firmware and time.monotonic() < deadline:
            time.sleep(0.005)
        service.prepare(confirmations)
        service.start_test(confirmations=confirmations)
        transport.queue.put(esc())
        deadline = time.monotonic() + 1
        while not service.snapshot()["sample_count"] and time.monotonic() < deadline:
            time.sleep(0.005)
        assert service.snapshot()["sample_count"] >= 1
    finally:
        service.disconnect()


def test_demo_worker_logs_without_hardware_or_ui(tmp_path):
    from backend.simulation import DemoSession
    demo = DemoSession(seed=42, log_directory=tmp_path, sample_period_s=0.05)
    demo.start(throttle=25, duration_s=0.2)
    try:
        deadline = time.monotonic() + 2
        while demo.snapshot()["state"] == "RUNNING" and time.monotonic() < deadline:
            time.sleep(0.01)
        snapshot = demo.snapshot()
        assert snapshot["state"] == "COMPLETE"
        assert snapshot["sample_count"] == 4
        frame = demo.data_frame()
        assert frame["is_simulated"].all()
        assert frame["session_id"].nunique() == 1
        assert snapshot["energy_j"] > 0
        with open(snapshot["log_path"], encoding="utf-8") as handle:
            assert len(list(csv.DictReader(handle))) == 4
    finally:
        demo.stop()


def test_demo_reproducible_fixed_command_history():
    from backend.simulation import DemoSession
    frames = []
    for _ in range(2):
        demo = DemoSession(seed=42, sample_period_s=0.05)
        demo.start(throttle=35, duration_s=0.2)
        deadline = time.monotonic() + 2
        while demo.snapshot()["state"] == "RUNNING" and time.monotonic() < deadline:
            time.sleep(0.01)
        demo.stop()
        frames.append(demo.data_frame())
    assert frames[0]["rpm"].tolist() == frames[1]["rpm"].tolist()
    assert frames[0]["energy_j"].tolist() == frames[1]["energy_j"].tolist()


def test_demo_virtual_throttle_changes_during_background_session():
    from backend.simulation import DemoSession
    demo = DemoSession(seed=42, sample_period_s=0.02)
    demo.start(throttle=10, duration_s=0.3)
    try:
        deadline = time.monotonic() + 1
        while demo.snapshot()["sample_count"] < 1 and time.monotonic() < deadline:
            time.sleep(0.005)
        demo.set_throttle(50)
        deadline = time.monotonic() + 1
        while demo.snapshot()["sample_count"] < 3 and time.monotonic() < deadline:
            time.sleep(0.005)
    finally:
        demo.stop()
    assert set(demo.data_frame()["throttle_command_pct"].tolist()) == {10.0, 50.0}
