"""Background empirical demo. It never opens PyMAVLink or sends hardware commands."""
from datetime import datetime, timezone
import math
import threading
import time
import uuid

from adapters.simulator import MotorSimulator
from .telemetry import SessionLogger


class DemoSession:
    def __init__(self, seed=42, log_directory=None, sample_period_s=0.1):
        if not 0.02 <= sample_period_s <= 1.0:
            raise ValueError("Periode simulasi harus antara 0.02 dan 1 detik.")
        self.seed = seed
        self.log_directory = log_directory
        self.sample_period_s = float(sample_period_s)
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._logger = None
        self._samples = []
        self._state = "READY"
        self._message = "DEMO DATA — NOT MEASURED. Simulator siap."
        self._session_id = ""
        self._throttle = 30.0
        self._duration_s = 20.0

    def start(self, throttle=30.0, duration_s=20.0):
        if not math.isfinite(duration_s) or not 0.2 <= duration_s <= 300:
            raise ValueError("Durasi demo harus 0.2–300 detik.")
        if not math.isfinite(float(throttle)) or not 0 <= float(throttle) <= 100:
            raise ValueError("Virtual throttle harus 0–100%.")
        with self._lock:
            if self._state == "RUNNING":
                raise ValueError("Sesi demo masih berjalan.")
            self._throttle = float(throttle)
            self._stop.clear()
            self._duration_s = float(duration_s)
            self._session_id = "demo-" + uuid.uuid4().hex[:12]
            self._simulator = MotorSimulator(seed=self.seed, session_id=self._session_id)
            self._samples = []
            self._logger = SessionLogger(self.log_directory, self._session_id) if self.log_directory else None
            self._state = "RUNNING"
            self._message = "DEMO DATA — NOT MEASURED. Sesi simulasi sedang berjalan."
            self._thread = threading.Thread(target=self._run, daemon=True, name="bldc-demo")
            self._thread.start()
        return self._session_id

    def set_throttle(self, throttle):
        if not math.isfinite(float(throttle)) or not 0 <= float(throttle) <= 100:
            raise ValueError("Virtual throttle harus 0–100%.")
        with self._lock:
            self._throttle = float(throttle)

    def _run(self):
        # A fixed simulation step and seed provide reproducible samples for a fixed command history.
        elapsed = 0.0
        next_tick = time.monotonic()
        try:
            while not self._stop.is_set() and elapsed < self._duration_s - 1e-9:
                with self._lock:
                    dt = min(self.sample_period_s, self._duration_s - elapsed)
                    row = self._simulator.step(self._throttle, dt)
                    row["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
                    self._samples.append(row)
                    if self._logger:
                        self._logger.append(row)
                elapsed += dt
                next_tick += self.sample_period_s
                self._stop.wait(max(0.0, next_tick - time.monotonic()))
            with self._lock:
                self._state = "COMPLETE"
                self._message = "DEMO DATA — NOT MEASURED. Sesi simulasi selesai; data siap diekspor."
        except Exception as exc:
            with self._lock:
                self._state = "FAULT"
                self._message = f"Simulator gagal: {exc}"
        finally:
            if self._logger:
                self._logger.close()

    def stop(self):
        self._stop.set()
        thread = self._thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2.0)

    def snapshot(self):
        with self._lock:
            latest = self._samples[-1].copy() if self._samples else {}
            return {
                "state": self._state, "message": self._message, "session_id": self._session_id,
                "latest": latest, "energy_j": latest.get("energy_j", 0.0),
                "energy_wh": latest.get("energy_wh", 0.0), "sample_count": len(self._samples),
                "is_simulated": True, "throttle_pct": self._throttle,
                "log_path": str(self._logger.path) if self._logger else None,
            }

    def data_frame(self):
        import pandas as pd
        with self._lock:
            return pd.DataFrame(self._samples).copy()
