"""Lightweight JSON-file-based conversion history storage."""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any


class HistoryStore:
    """Thread-safe JSON file history store."""

    def __init__(self, filepath: str | None = None):
        if filepath is None:
            data_dir = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "data"))
            os.makedirs(data_dir, exist_ok=True)
            filepath = os.path.join(data_dir, "history.json")
        self._filepath = filepath
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _read(self) -> list[dict]:
        if not os.path.exists(self._filepath):
            return []
        try:
            with open(self._filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []

    def _write(self, records: list[dict]) -> None:
        tmp = self._filepath + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self._filepath)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def add(
        self,
        job_id: str,
        title: str = "",
        authors: str = "",
        provider: str = "",
        model: str = "",
        framework: str = "",
        difficulty: str = "",
        size_kb: int = 0,
        extra: dict[str, Any] | None = None,
    ) -> dict:
        record = {
            "job_id": job_id,
            "title": title,
            "authors": authors,
            "provider": provider,
            "model": model,
            "framework": framework,
            "difficulty": difficulty,
            "size_kb": size_kb,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **(extra or {}),
        }
        with self._lock:
            records = self._read()
            records.insert(0, record)  # newest first
            # Keep at most 100 records
            records = records[:100]
            self._write(records)
        return record

    def get_all(self) -> list[dict]:
        with self._lock:
            return self._read()

    def get_by_id(self, job_id: str) -> dict | None:
        with self._lock:
            for r in self._read():
                if r.get("job_id") == job_id:
                    return r
        return None

    def delete_by_id(self, job_id: str) -> bool:
        with self._lock:
            records = self._read()
            filtered = [r for r in records if r.get("job_id") != job_id]
            if len(filtered) == len(records):
                return False
            self._write(filtered)
            return True

    def clear(self) -> None:
        with self._lock:
            self._write([])
