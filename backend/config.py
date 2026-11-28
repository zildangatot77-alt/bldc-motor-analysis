"""Fail-closed deployment configuration for the supervised local test bench."""
from dataclasses import dataclass
import os


def parse_esc_motor_map(value):
    """Map zero-based telemetry ESC indices to one-based Motor Test sequence numbers."""
    if not value.strip():
        return ()
    try:
        return tuple(tuple(int(part.strip()) for part in item.split(":")) for item in value.split(","))
    except ValueError as exc:
        raise ValueError("BLDC_ESC_MOTOR_MAP memakai format 0:1,1:3 (indeks ESC:urutan Motor Test).") from exc


@dataclass(frozen=True)
class AppConfig:
    mode: str = "cloud"
    hardware_enabled: bool = False
    sitl_qualified: bool = False
    bind_address: str = ""
    max_throttle_pct: float = 15.0
    max_duration_s: float = 10.0
    heartbeat_timeout_s: float = 3.0
    telemetry_timeout_s: float = 2.0
    ack_timeout_s: float = 2.0
    log_directory: str = "data/live"
    expected_system: int = 1
    expected_component: int = 1
    rpm_motor_id: int | None = None
    esc_motor_map: tuple[tuple[int, int], ...] = ()

    def __post_init__(self):
        mapping = tuple(self.esc_motor_map.items()) if isinstance(self.esc_motor_map, dict) else tuple(self.esc_motor_map)
        esc_indices, motor_sequences = set(), set()
        for entry in mapping:
            if len(entry) != 2:
                raise ValueError("Setiap mapping ESC harus memiliki indeks ESC dan urutan Motor Test.")
            esc_index, motor_sequence = entry
            if (isinstance(esc_index, bool) or isinstance(motor_sequence, bool)
                    or not isinstance(esc_index, int) or not isinstance(motor_sequence, int)
                    or not 0 <= esc_index <= 63 or not 1 <= motor_sequence <= 8):
                raise ValueError("Mapping memerlukan indeks ESC 0–63 dan urutan Motor Test 1–8.")
            if esc_index in esc_indices or motor_sequence in motor_sequences:
                raise ValueError("Indeks ESC dan target urutan Motor Test pada mapping harus unik.")
            esc_indices.add(esc_index)
            motor_sequences.add(motor_sequence)
        if self.rpm_motor_id is not None and not 1 <= self.rpm_motor_id <= 8:
            raise ValueError("BLDC_RPM_MOTOR_ID harus 1–8.")
        object.__setattr__(self, "esc_motor_map", mapping)

    @classmethod
    def from_env(cls):
        # Read the actual Streamlit listener, not a separate promise that it is local.
        try:
            import streamlit as st
            bind = st.get_option("server.address") or ""
        except (ImportError, RuntimeError):
            bind = ""
        return cls(
            mode=os.getenv("BLDC_MODE", "cloud").lower(),
            hardware_enabled=os.getenv("BLDC_ENABLE_HARDWARE", "0") == "1",
            sitl_qualified=os.getenv("BLDC_SITL_QUALIFIED", "0") == "1",
            bind_address=bind,
            max_throttle_pct=min(30.0, max(1.0, float(os.getenv("BLDC_MAX_THROTTLE_PCT", "15")))),
            max_duration_s=min(30.0, max(0.5, float(os.getenv("BLDC_MAX_DURATION_S", "10")))),
            log_directory=os.getenv("BLDC_LOG_DIRECTORY", "data/live"),
            expected_system=int(os.getenv("BLDC_TARGET_SYSTEM", "1")),
            expected_component=int(os.getenv("BLDC_TARGET_COMPONENT", "1")),
            rpm_motor_id=int(os.environ["BLDC_RPM_MOTOR_ID"]) if os.getenv("BLDC_RPM_MOTOR_ID") else None,
            esc_motor_map=parse_esc_motor_map(os.getenv("BLDC_ESC_MOTOR_MAP", "")),
        )

    @property
    def actuation_allowed(self):
        return not self.block_reason

    @property
    def block_reason(self):
        if self.mode != "local":
            return "Cloud Mode: kendali hardware tidak tersedia. Gunakan aplikasi lokal pada komputer test bench."
        if self.bind_address not in {"127.0.0.1", "::1", "localhost"}:
            return "Kendali ditolak: server harus terikat ke alamat loopback (127.0.0.1)."
        if not self.hardware_enabled:
            return "Hardware dinonaktifkan. Aktifkan BLDC_ENABLE_HARDWARE=1 hanya di test bench lokal."
        if not self.sitl_qualified:
            return "Kualifikasi SITL belum dinyatakan. Jalankan harness dan pemeriksaan operator sebelum BLDC_SITL_QUALIFIED=1."
        return ""
