"""Independent telemetry worker and durable append-only session CSV logger."""
import csv
import threading
from pathlib import Path


class SessionLogger:
    def __init__(self, directory, session_id):
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        self.path = path / f"{session_id}.csv"
        self._file = self.path.open("x", newline="", encoding="utf-8")
        self._writer = None
        self._lock = threading.Lock()

    def append(self, sample):
        with self._lock:
            if self._file.closed:
                return
            if self._writer is None:
                self._writer = csv.DictWriter(self._file, fieldnames=list(sample))
                self._writer.writeheader()
            self._writer.writerow(sample)
            self._file.flush()

    def close(self):
        with self._lock:
            self._file.close()


class TelemetryWorker:
    def __init__(self, transport, on_message, on_tick, on_error):
        self.transport = transport
        self.on_message, self.on_tick, self.on_error = on_message, on_tick, on_error
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True, name="bldc-telemetry")

    def start(self):
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            try:
                message = self.transport.recv(timeout=0.1)
                if message is not None:
                    self.on_message(message)
                self.on_tick()
            except Exception as exc:
                if not self._stop.is_set():
                    self.on_error(str(exc))
                return

    def stop(self):
        self._stop.set()
        if self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(timeout=1.0)
