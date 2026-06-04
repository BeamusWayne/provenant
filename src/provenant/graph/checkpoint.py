"""Durable checkpointing for the audit graph.

After every node the orchestrator persists the full :class:`AuditState` keyed by
``thread_id``. Kill the process mid-audit and a fresh one reloads the last
checkpoint and resumes exactly where it paused. The default backend is SQLite via
the stdlib — no service to run — and the same protocol accepts an in-memory store
for tests or Postgres in production.
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Protocol

from provenant.graph.state import AuditState

__all__ = ["Checkpointer", "MemoryCheckpointer", "SqliteCheckpointer"]


class Checkpointer(Protocol):
    def save(self, state: AuditState) -> None: ...

    def load(self, thread_id: str) -> AuditState | None: ...


class MemoryCheckpointer:
    """In-process checkpoints (tests, ephemeral demos)."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    def save(self, state: AuditState) -> None:
        self._store[state.thread_id] = state.model_dump_json()

    def load(self, thread_id: str) -> AuditState | None:
        raw = self._store.get(thread_id)
        return AuditState.model_validate_json(raw) if raw is not None else None


class SqliteCheckpointer:
    """SQLite-backed checkpoints. One row per thread, upserted each step."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS checkpoints ("
                "thread_id TEXT PRIMARY KEY, state TEXT NOT NULL, updated_at TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30.0)

    def save(self, state: AuditState) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO checkpoints(thread_id, state, updated_at) "
                "VALUES(?, ?, datetime('now')) "
                "ON CONFLICT(thread_id) DO UPDATE SET state=excluded.state, "
                "updated_at=excluded.updated_at",
                (state.thread_id, state.model_dump_json()),
            )

    def load(self, thread_id: str) -> AuditState | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT state FROM checkpoints WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        if row is None:
            return None
        return AuditState.model_validate_json(row[0])
