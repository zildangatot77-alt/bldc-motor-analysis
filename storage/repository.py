"""Transactional SQLite storage for local experiment snapshots."""

from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import sqlite3
from typing import Any
from uuid import uuid4

import pandas as pd


class SessionRepository:
    """Store complete data snapshots without depending on a running UI.

    Use this repository only in local mode. A managed cloud filesystem may be
    ephemeral and must not be represented as durable multi-user storage.
    """

    def __init__(self, path: str | Path = "data/sessions.sqlite3") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS experiment_sessions (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    sample_count INTEGER NOT NULL,
                    metadata_json TEXT NOT NULL,
                    frame_json TEXT NOT NULL
                )"""
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout=15000")
        return connection

    def save_session(
        self, frame: pd.DataFrame, metadata: dict[str, Any] | None = None
    ) -> str:
        if not isinstance(frame, pd.DataFrame) or frame.empty:
            raise ValueError("Sesi kosong tidak dapat disimpan.")
        if frame.columns.duplicated().any():
            raise ValueError("Nama kolom duplikat tidak dapat disimpan.")
        session_id = str(uuid4())
        details = dict(metadata or {})
        if "session_id" in frame:
            details.setdefault("dataset_session_ids", frame["session_id"].dropna().astype(str).unique().tolist())
        if "source" in frame:
            details.setdefault("source", ", ".join(frame["source"].dropna().astype(str).unique()))
        if "is_simulated" in frame:
            values = frame["is_simulated"].dropna()
            details.setdefault("is_simulated", bool(values.eq(True).any() or values.astype(str).str.lower().isin(["true", "1"]).any()))
        created_at = datetime.now(timezone.utc).isoformat()
        payload = frame.reset_index(drop=True).to_json(orient="table", date_format="iso", index=False)
        encoded_metadata = json.dumps(details, ensure_ascii=False, default=str, allow_nan=False)
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO experiment_sessions VALUES (?, ?, ?, ?, ?)",
                (session_id, created_at, len(frame), encoded_metadata, payload),
            )
        return session_id

    def list_sessions(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            records = connection.execute(
                "SELECT id, created_at, sample_count, metadata_json FROM experiment_sessions ORDER BY created_at DESC"
            ).fetchall()
        result = []
        for record in records:
            metadata = json.loads(record["metadata_json"])
            result.append({
                "id": record["id"],
                "session_id": record["id"],
                "created_at": record["created_at"],
                "sample_count": record["sample_count"],
                "source": metadata.get("source", "Tidak dicatat"),
                "is_simulated": metadata.get("is_simulated", False),
                "metadata": metadata,
            })
        return result

    def load_session(self, session_id: str) -> pd.DataFrame:
        with self._connect() as connection:
            record = connection.execute(
                "SELECT frame_json FROM experiment_sessions WHERE id = ?", (str(session_id),)
            ).fetchone()
        if record is None:
            raise KeyError(f"Sesi tidak ditemukan: {session_id}")
        return pd.read_json(StringIO(record["frame_json"]), orient="table")

    def load_metadata(self, session_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            record = connection.execute(
                "SELECT metadata_json FROM experiment_sessions WHERE id = ?", (str(session_id),)
            ).fetchone()
        if record is None:
            raise KeyError(f"Sesi tidak ditemukan: {session_id}")
        return json.loads(record["metadata_json"])
