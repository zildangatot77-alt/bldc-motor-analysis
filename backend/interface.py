"""Optional PyMAVLink transport. This layer never arms or overrides RC."""
import time
from .safety import SafetyError, validate_endpoint


class MavlinkTransport:
    def __init__(self, config):
        self.config = config
        self.connection = None
        self.target_system = config.expected_system
        self.target_component = config.expected_component

    def connect(self, endpoint, baud=115200):
        endpoint = validate_endpoint(endpoint)
        try:
            from pymavlink import mavutil
        except ImportError as exc:
            raise SafetyError("PyMAVLink belum terpasang. Install requirements-local.txt pada komputer lokal.") from exc
        self.connection = mavutil.mavlink_connection(
            endpoint, baud=baud, source_system=255, source_component=190,
            dialect="ardupilotmega", autoreconnect=False,
        )
        # Discovery is restricted to the configured autopilot, not the first GCS heartbeat.
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            message = self.connection.recv_match(type="HEARTBEAT", blocking=True, timeout=0.2)
            if message and message.get_srcSystem() == self.target_system and message.get_srcComponent() == self.target_component:
                if message.autopilot != 3 or message.type not in {2, 3, 4, 13, 14, 15, 29, 35}:
                    self.close()
                    raise SafetyError("Target bukan autopilot ArduPilot multicopter yang didukung.")
                return message
        self.close()
        raise SafetyError("Heartbeat target tidak ditemukan dalam 5 detik; koneksi ditutup.")

    def request_version(self):
        # MAV_CMD_REQUEST_MESSAGE / AUTOPILOT_VERSION; read-only discovery.
        self.connection.mav.command_long_send(self.target_system, self.target_component, 512, 0, 148, 0, 0, 0, 0, 0, 0)

    def recv(self, timeout=0.1):
        return self.connection.recv_match(blocking=True, timeout=timeout)

    def motor_test(self, motor_id, throttle_pct, duration_s):
        if not self.config.actuation_allowed:
            raise SafetyError(self.config.block_reason)
        # COMMAND_LONG(209): instance, PERCENT, throttle, timeout, one motor, default order, unused.
        self.connection.mav.command_long_send(
            self.target_system, self.target_component, 209, 0,
            motor_id, 0, throttle_pct, duration_s, 1, 0, 0,
        )

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
