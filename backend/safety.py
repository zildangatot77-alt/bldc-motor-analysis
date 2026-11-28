"""Operator checks are required afresh for each individual test."""
import math
import re
import threading
import time


class SafetyError(RuntimeError):
    pass


class ActuationLease:
    """One process-wide motor test; uncertainty remains reserved after disconnect/fault."""
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._owner = None
        self._until = 0.0

    def acquire(self, owner, duration_s):
        with self._lock:
            now = self._clock()
            if self._owner is not None and now < self._until:
                raise SafetyError("Uji motor lain masih aktif atau penghentiannya belum pasti. Tunggu batas timeout dan periksa test bench.")
            self._owner, self._until = owner, now + duration_s

    def release(self, owner):
        with self._lock:
            if self._owner == owner:
                self._owner, self._until = None, 0.0

    def reserve_stop(self, owner, duration_s):
        with self._lock:
            now = self._clock()
            if self._owner not in (None, owner) and now < self._until:
                raise SafetyError("Permintaan stop berasal dari sesi lama ketika sesi motor lain aktif; gunakan operator test bench.")
            self._owner = owner
            self._until = max(self._until, now + duration_s)


CONFIRMATIONS = (
    "propeller_removed", "mount_secure", "operator_present", "emergency_cutoff",
    "mapping_verified", "firmware_verified",
)


def validate_confirmations(confirmations):
    missing = [key for key in CONFIRMATIONS if confirmations.get(key) is not True]
    if missing:
        raise SafetyError("Pemeriksaan operator belum lengkap: " + ", ".join(missing))


def validate_endpoint(endpoint):
    endpoint = endpoint.strip()
    if re.fullmatch(r"COM[1-9][0-9]*", endpoint, re.IGNORECASE):
        return endpoint
    if re.fullmatch(r"/dev/(ttyUSB|ttyACM|ttyS)[0-9]+", endpoint):
        return endpoint
    match = re.fullmatch(r"(?:udp|udpin|udpout):(127\.0\.0\.1|localhost):([0-9]+)", endpoint)
    if match and 1 <= int(match.group(2)) <= 65535:
        return endpoint.replace("localhost", "127.0.0.1")
    raise SafetyError("Gunakan port COM/USB serial atau UDP 127.0.0.1. Endpoint jaringan publik ditolak.")


def validate_request(config, motor_id, throttle_pct, duration_s):
    if not config.actuation_allowed:
        raise SafetyError(config.block_reason)
    if isinstance(motor_id, bool) or int(motor_id) != motor_id or not 1 <= motor_id <= 8:
        raise SafetyError("Pilih tepat satu instance motor, antara 1 dan 8.")
    if not math.isfinite(throttle_pct) or not 0 < throttle_pct <= config.max_throttle_pct:
        raise SafetyError(f"Throttle harus > 0 dan <= {config.max_throttle_pct:g}%.")
    if not math.isfinite(duration_s) or not 0 < duration_s <= config.max_duration_s:
        raise SafetyError(f"Durasi harus > 0 dan <= {config.max_duration_s:g} detik.")
