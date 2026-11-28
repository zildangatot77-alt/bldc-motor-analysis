"""Supervised, in-process local service. No HTTP or remote motor-control endpoint."""
from datetime import datetime, timezone
from enum import Enum
import math
import threading
import time
import uuid

from .commands import CommandService
from .config import AppConfig
from .interface import MavlinkTransport
from .safety import ActuationLease, SafetyError, validate_confirmations, validate_endpoint, validate_request
from .telemetry import SessionLogger, TelemetryWorker


_ACTUATION_LEASE = ActuationLease()


class BenchState(str, Enum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTED = "CONNECTED"
    READY = "READY"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    COMPLETE = "COMPLETE"
    FAULT = "FAULT"


class LocalTestBench:
    def __init__(self, config=None, *, transport=None, clock=time.monotonic, start_worker=True):
        self.config = config or AppConfig.from_env()
        self.transport = transport or MavlinkTransport(self.config)
        self.commands = CommandService(self.transport, self.config)
        self.clock, self.start_worker = clock, start_worker
        self.state = BenchState.DISCONNECTED
        self.message = "Belum terhubung."
        self._lock = threading.RLock()
        self._worker = None
        self._logger = None
        self._heartbeat_at = None
        self._esc = {}
        self._battery = {}
        self._firmware = ""
        self._autopilot_valid = False
        self._armed = False
        self._session_id = ""
        self._samples = []
        self._energy_j = 0.0
        self._previous = None
        self._motor_id = 1
        self._throttle_pct = 0.0
        self._deadline = None
        self._started_at = None
        self._stopping_at = None
        self._stop_scheduled = False
        self._stop_ack = False
        self._stop_confirmed = False
        self._ready_until = 0.0
        self._last_log_at = -math.inf
        self._last_sample_received_at = -math.inf
        self._esc_motor_map = dict(self.config.esc_motor_map)
        self._lease_owner = uuid.uuid4().hex

    def connect(self, endpoint, baud=115200):
        if self.config.mode != "local":
            raise SafetyError(self.config.block_reason)
        validate_endpoint(endpoint)
        if self.state != BenchState.DISCONNECTED:
            raise SafetyError("Putuskan koneksi sebelumnya terlebih dahulu.")
        self._heartbeat_at, self._firmware = None, ""
        self._esc, self._battery = {}, {}
        self._autopilot_valid = False
        try:
            heartbeat = self.transport.connect(endpoint, baud)
            self.state = BenchState.CONNECTED
            self._ingest(heartbeat)
            self._worker = TelemetryWorker(self.transport, self._ingest, self._tick, self._fault)
            if self.start_worker:
                self._worker.start()
            self.transport.request_version()
            self.message = "Terhubung. Menunggu versi firmware dan telemetri motor."
        except Exception:
            self.transport.close()
            self.state = BenchState.DISCONNECTED
            raise

    def _health_check(self, motor_id=None):
        now = self.clock()
        if self._heartbeat_at is None or now - self._heartbeat_at > self.config.heartbeat_timeout_s:
            raise SafetyError("Heartbeat target hilang atau kedaluwarsa.")
        if not self._autopilot_valid or not self._firmware:
            raise SafetyError("Identitas ArduPilot multicopter dan AUTOPILOT_VERSION belum terverifikasi.")
        if self._armed:
            raise SafetyError("Flight controller harus disarmed sebelum motor test.")
        sample = self._esc.get(motor_id or self._motor_id, {})
        if not sample or now - sample.get("received_at", -math.inf) > self.config.telemetry_timeout_s:
            raise SafetyError("Telemetri RPM motor belum tersedia/kedaluwarsa; konfigurasikan BLDC_ESC_MOTOR_MAP atau BLDC_RPM_MOTOR_ID.")
        if sample.get("rpm") is None or not math.isfinite(sample["rpm"]) or sample["rpm"] < 0:
            raise SafetyError("Telemetri RPM motor yang dipilih invalid; motor test ditolak.")

    def prepare(self, confirmations, motor_id=1):
        if not self.config.actuation_allowed:
            raise SafetyError(self.config.block_reason)
        validate_confirmations(confirmations)
        if self.state not in {BenchState.CONNECTED, BenchState.COMPLETE, BenchState.READY}:
            raise SafetyError("Persiapan hanya tersedia setelah terhubung atau setelah uji selesai.")
        with self._lock:
            self._health_check(motor_id)
            self._motor_id = int(motor_id)
            self.state = BenchState.READY
            self._ready_until = self.clock() + 30.0
            self.message = "READY: konfirmasi berlaku satu uji selama 30 detik."

    def start_test(self, motor_id=1, throttle_pct=5.0, duration_s=3.0, confirmations=None):
        validate_request(self.config, motor_id, float(throttle_pct), float(duration_s))
        validate_confirmations(confirmations or {})
        with self._lock:
            if self.state != BenchState.READY or self.clock() > self._ready_until:
                raise SafetyError("Uji memerlukan persiapan operator yang baru dan state READY.")
            self._health_check(int(motor_id))
            self._ready_until = 0.0  # consume before any command or possible exception
            # Hold even after disconnect or a failed ACK: the original bounded command may still run.
            _ACTUATION_LEASE.acquire(self._lease_owner, float(duration_s) + self.config.ack_timeout_s + 1.0)
            self._motor_id, self._throttle_pct = int(motor_id), float(throttle_pct)
            self._session_id = "bench-" + uuid.uuid4().hex[:12]
            self._samples, self._energy_j, self._previous = [], 0.0, None
            self._stop_ack, self._stop_confirmed, self._stop_scheduled = False, False, False
            self._started_at = self.clock()
            self._deadline = self._started_at + float(duration_s)
            self._stopping_at = None
            self._last_log_at = -math.inf
            self._last_sample_received_at = -math.inf
            try:
                self._logger = SessionLogger(self.config.log_directory, self._session_id)
            except Exception:
                _ACTUATION_LEASE.release(self._lease_owner)  # no command was sent
                raise
            self.state = BenchState.RUNNING
            self.message = "Perintah dikirim sekali; menunggu ACK firmware."
        try:
            self.commands.motor_test(self._motor_id, self._throttle_pct, float(duration_s))
            with self._lock:
                if self.state == BenchState.RUNNING:
                    self.message = "RUNNING: firmware menerima perintah; timeout tetap berlaku tanpa refresh UI."
        except Exception as exc:
            self._fault(str(exc))
            raise

    def request_stop(self):
        with self._lock:
            if self.state not in {BenchState.RUNNING, BenchState.STOPPING, BenchState.FAULT} or not self._session_id:
                return
            if self._stopping_at is not None:
                return  # never resend automatically after a failure
            _ACTUATION_LEASE.reserve_stop(self._lease_owner, self.config.ack_timeout_s + 1.0)
            self._stopping_at = self.clock()
            self._stop_scheduled = True
            self.state = BenchState.STOPPING
            self.message = "STOPPING: permintaan stop tambahan; siapkan pemutus daya fisik."
        try:
            # ArduCopter motor_test.cpp uses timeout=0 to expire the test immediately.
            # An ACK alone never proves that physical rotation has stopped.
            self.commands.motor_test(self._motor_id, 0.0, 0.0)
            self._stop_ack = True
        except Exception as exc:
            self._fault(str(exc) + " Gunakan pemutus daya fisik bila motor masih bergerak.")

    def _fault(self, message):
        with self._lock:
            self.state = BenchState.FAULT
            self.message = "FAULT: " + message
            self._ready_until = 0.0
            # No reconnect, no retries, no assumption that lost MAVLink stopped a motor.
            if self._logger is not None:
                self._logger.close()

    def _ingest(self, message):
        kind = message.get_type()
        if kind == "COMMAND_ACK":
            self.commands.accept_ack(message)
            return
        if (message.get_srcSystem() != self.config.expected_system
                or message.get_srcComponent() != self.config.expected_component):
            return
        now = self.clock()
        with self._lock:
            if kind == "HEARTBEAT":
                self._heartbeat_at = now
                self._armed = bool(message.base_mode & 128)
                self._autopilot_valid = message.autopilot == 3 and message.type in {2, 3, 4, 13, 14, 15, 29, 35}
            elif kind == "AUTOPILOT_VERSION":
                version = int(message.flight_sw_version)
                if version > 0:
                    self._firmware = f"ArduPilot {version >> 24}.{(version >> 16) & 255}.{(version >> 8) & 255} (type {version & 255})"
            elif kind == "ESC_STATUS":
                for index in range(4):
                    esc_index = int(message.index) + index
                    motor_id = self._esc_motor_map.get(esc_index)
                    if motor_id is None:
                        continue
                    self._esc[motor_id] = self._sample(
                        message.rpm[index], message.voltage[index], message.current[index],
                        now, "ESC_STATUS", getattr(message, "time_usec", None), esc_index,
                    )
            elif kind.startswith("ESC_TELEMETRY_"):
                try:
                    first = int(kind.split("_")[2])
                    for index in range(4):
                        esc_index = first - 1 + index
                        motor_id = self._esc_motor_map.get(esc_index)
                        if motor_id is None:
                            continue
                        self._esc[motor_id] = self._sample(
                            message.rpm[index], message.voltage[index] / 100.0,
                            message.current[index] / 100.0, now, kind, None, esc_index,
                        )
                except (AttributeError, IndexError, ValueError):
                    return
            elif kind == "RPM" and self.config.rpm_motor_id is not None:
                self._esc[self.config.rpm_motor_id] = self._sample(message.rpm1, None, None, now, "RPM.rpm1 (mapping operator)", None)
            elif kind == "BATTERY_STATUS" and int(message.id) == 0:
                cells = [v for v in message.voltages if 0 < v < 65535]
                self._battery = {
                    "voltage_v": sum(cells) / 1000.0 if cells else None,
                    "current_a": message.current_battery / 100.0 if message.current_battery >= 0 else None,
                    "received_at": now,
                }
            if self.state in {BenchState.RUNNING, BenchState.STOPPING} and (
                    kind in {"ESC_STATUS", "RPM"} or kind.startswith("ESC_TELEMETRY_")):
                self._record(now)

    @staticmethod
    def _sample(rpm, voltage, current, now, source, source_time, esc_index=None):
        def finite(value):
            return float(value) if value is not None and math.isfinite(float(value)) else None
        return {"rpm": finite(rpm), "voltage_v": finite(voltage), "current_a": finite(current),
                "received_at": now, "sensor_source": source, "telemetry_time_usec": source_time,
                "esc_index": esc_index}

    def _record(self, now):
        if now - self._last_log_at < 0.05:
            return
        sample = dict(self._esc.get(self._motor_id, {}))
        if not sample or now - sample["received_at"] > self.config.telemetry_timeout_s:
            return
        if sample["received_at"] < self._started_at or sample["received_at"] <= self._last_sample_received_at:
            return  # unrelated ESC messages cannot repeat cached selected-motor samples
        self._last_log_at = now
        self._last_sample_received_at = sample["received_at"]
        electrical_source = sample["sensor_source"]
        # Never pair ESC voltage with battery current: fallback uses both battery values.
        if sample["voltage_v"] is None or sample["current_a"] is None:
            battery = self._battery
            if battery and now - battery["received_at"] <= self.config.telemetry_timeout_s:
                sample.update(voltage_v=battery["voltage_v"], current_a=battery["current_a"])
                electrical_source = "BATTERY_STATUS[0] (seluruh sistem, bukan arus ESC individual)"
        voltage, current = sample["voltage_v"], sample["current_a"]
        power = voltage * current if voltage is not None and current is not None and voltage >= 0 and current >= 0 else None
        elapsed = now - self._started_at
        if self._previous is not None and power is not None:
            previous_t, previous_power = self._previous
            dt = elapsed - previous_t
            if previous_power is not None and 0 < dt <= self.config.telemetry_timeout_s:
                self._energy_j += 0.5 * (previous_power + power) * dt
        self._previous = (elapsed, power)
        row = {
            "time_s": elapsed, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "throttle_command_pct": self._throttle_pct if self.state == BenchState.RUNNING else 0.0,
            "rpm": sample["rpm"], "voltage_v": voltage, "current_a": current, "power_w": power,
            "motor_id": self._motor_id, "session_id": self._session_id,
            "test_type": "local_motor_test", "source": "ArduPilot MAVLink", "is_simulated": False,
            "valid_flag": sample["rpm"] is not None and sample["rpm"] >= 0,
            "sensor_source": sample["sensor_source"],
            "esc_index": sample["esc_index"],
            "electrical_source": electrical_source, "telemetry_time_usec": sample["telemetry_time_usec"],
            "voltage_source": electrical_source, "current_source": electrical_source,
            "energy_j": self._energy_j, "energy_wh": self._energy_j / 3600.0,
        }
        self._samples.append(row)
        if self._logger is not None:
            self._logger.append(row)
        if (self.state == BenchState.STOPPING and self._stop_ack and sample["rpm"] is not None
                and 0 <= sample["rpm"] < 50 and sample["received_at"] > self._stopping_at):
            self._stop_confirmed = True
            self.state = BenchState.COMPLETE
            self.message = "COMPLETE: ACK stop dan telemetri RPM rendah diterima; pastikan secara visual motor berhenti."
            self._logger.close()
            _ACTUATION_LEASE.release(self._lease_owner)

    def _tick(self):
        with self._lock:
            if self.state == BenchState.READY and self.clock() > self._ready_until:
                self.state = BenchState.CONNECTED
                self.message = "Konfirmasi operator kedaluwarsa. Siapkan ulang sebelum uji."
            if self.state not in {BenchState.RUNNING, BenchState.STOPPING}:
                return
            now = self.clock()
            sample = self._esc.get(self._motor_id, {})
            if (self._heartbeat_at is None or now - self._heartbeat_at > self.config.heartbeat_timeout_s
                    or now - sample.get("received_at", -math.inf) > self.config.telemetry_timeout_s):
                self._fault("Koneksi/telemetri hilang. Perintah tidak diulangi. Timeout firmware tetap terbatas; stop fisik belum terkonfirmasi.")
                return
            if sample.get("rpm") is None or not math.isfinite(sample["rpm"]) or sample["rpm"] < 0:
                self._fault("Telemetri RPM invalid. Perintah tidak diulangi; stop fisik belum terkonfirmasi.")
                return
            if self.state == BenchState.RUNNING and now >= self._deadline and not self._stop_scheduled:
                self._stop_scheduled = True
                threading.Thread(target=self.request_stop, daemon=True, name="bldc-watchdog-stop").start()
            if self.state == BenchState.STOPPING and now - self._stopping_at > self.config.ack_timeout_s + 2.0:
                self._fault("Stop belum terkonfirmasi telemetri. Gunakan pemutus daya fisik bila diperlukan.")

    def disconnect(self):
        if self.state in {BenchState.RUNNING, BenchState.STOPPING}:
            self.request_stop()
        if self._worker is not None:
            self._worker.stop()
        self.transport.close()
        if self._logger is not None:
            self._logger.close()
        self.state = BenchState.DISCONNECTED
        self._ready_until = 0.0
        self.message = "Koneksi ditutup. Pemutusan koneksi bukan bukti motor telah berhenti."

    def snapshot(self):
        with self._lock:
            now = self.clock()
            latest = dict(self._esc.get(self._motor_id, {}))
            return {
                "state": self.state.value, "message": self.message,
                "heartbeat_age_s": now - self._heartbeat_at if self._heartbeat_at is not None else None,
                "telemetry_age_s": now - latest["received_at"] if latest else None,
                "firmware": self._firmware or "Belum tersedia", "target_system": self.config.expected_system,
                "target_component": self.config.expected_component, "session_id": self._session_id,
                "latest": self._samples[-1].copy() if self._samples else latest,
                "energy_j": self._energy_j, "energy_wh": self._energy_j / 3600.0,
                "stop_confirmed": self._stop_confirmed,
                "sample_count": len(self._samples), "log_path": str(self._logger.path) if self._logger else None,
                "esc_motor_map": dict(self._esc_motor_map),
            }

    def data_frame(self):
        import pandas as pd
        with self._lock:
            return pd.DataFrame(self._samples).copy()
