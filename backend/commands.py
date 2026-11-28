"""One outstanding command, matching source and fresh ACK; never automatic retries."""
import threading
from .safety import SafetyError


class CommandService:
    def __init__(self, transport, config):
        self.transport = transport
        self.config = config
        self._serial = threading.Lock()
        self._event = threading.Event()
        self._waiting = False
        self._result = None

    def accept_ack(self, message):
        if (self._waiting and message.command == 209
                and message.get_srcSystem() == self.config.expected_system
                and message.get_srcComponent() == self.config.expected_component
                and getattr(message, "target_system", 255) in (0, 255)
                and getattr(message, "target_component", 190) in (0, 190)):
            # IN_PROGRESS is not acceptance; wait for the terminal acknowledgment.
            if message.result != 5:
                self._result = int(message.result)
                self._event.set()

    def motor_test(self, motor_id, throttle_pct, duration_s):
        if not self.config.actuation_allowed:
            raise SafetyError(self.config.block_reason)
        with self._serial:
            self._event.clear()
            self._result = None
            self._waiting = True
            try:
                self.transport.motor_test(motor_id, throttle_pct, duration_s)
                if not self._event.wait(self.config.ack_timeout_s):
                    raise SafetyError("ACK motor test tidak diterima. Perintah tidak diulangi; status motor tidak diketahui.")
                if self._result != 0:
                    raise SafetyError(f"Firmware menolak motor test (MAV_RESULT={self._result}).")
            finally:
                self._waiting = False
