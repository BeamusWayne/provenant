"""Append-only, hash-chained audit ledger.

Every consequential act in an audit — an extraction, a rule fetch, a receipt, a
clarification answered, a verifier verdict, a letter dispatched — is appended
here. Two properties fall out:

* **Tamper-evidence.** Each entry's hash folds in the previous entry's hash, so
  altering or dropping any historical entry breaks the chain from that point on.
  :meth:`AuditLedger.verify_chain` re-derives the whole chain and reports the
  first break.
* **Idempotency.** An entry may carry an ``idempotency_key``. Appending a second
  entry with a key already in the ledger is a *no-op that returns the original* —
  so a side effect (e.g. "dispatch dispute letter") recorded before a crash is
  never dispatched twice when the durable graph resumes — the idempotent
  effect-ledger pattern (record the effect before performing it) in the live runtime.

The chaining logic is pure and storage-agnostic; persistence is a small protocol
(:class:`LedgerStore`) with an in-memory default and a JSONL file backend.
"""

from __future__ import annotations

import hashlib
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import BaseModel, ConfigDict

from provenant.core.money import canonical_bytes

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

__all__ = [
    "GENESIS_HASH",
    "AuditLedger",
    "JsonlLedgerStore",
    "LedgerEntry",
    "LedgerError",
    "LedgerStore",
    "MemoryLedgerStore",
]

GENESIS_HASH = "0" * 64


class LedgerError(RuntimeError):
    """Raised when the ledger chain is found inconsistent."""


class LedgerEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    seq: int
    prev_hash: str
    timestamp: datetime
    event_type: str
    idempotency_key: str | None
    payload: dict[str, Any]
    entry_hash: str

    def recompute_hash(self) -> str:
        return _hash_entry(
            prev_hash=self.prev_hash,
            seq=self.seq,
            timestamp=self.timestamp,
            event_type=self.event_type,
            idempotency_key=self.idempotency_key,
            payload=self.payload,
        )


def _hash_entry(
    *,
    prev_hash: str,
    seq: int,
    timestamp: datetime,
    event_type: str,
    idempotency_key: str | None,
    payload: dict[str, Any],
) -> str:
    body = canonical_bytes(
        {
            "prev_hash": prev_hash,
            "seq": seq,
            "timestamp": timestamp,
            "event_type": event_type,
            "idempotency_key": idempotency_key,
            "payload": payload,
        }
    )
    return hashlib.sha256(b"provenant-ledger:" + body).hexdigest()


class LedgerStore(Protocol):
    """Persistence for ledger entries. Implementations append and load in order."""

    def append(self, entry: LedgerEntry) -> None: ...

    def load(self) -> list[LedgerEntry]: ...


class MemoryLedgerStore:
    """In-process store (tests, ephemeral demos)."""

    def __init__(self) -> None:
        self._entries: list[LedgerEntry] = []

    def append(self, entry: LedgerEntry) -> None:
        self._entries.append(entry)

    def load(self) -> list[LedgerEntry]:
        return list(self._entries)


class JsonlLedgerStore:
    """Durable append-only JSONL file. Survives process restarts."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def append(self, entry: LedgerEntry) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(entry.model_dump_json() + "\n")

    def load(self) -> list[LedgerEntry]:
        if not self.path.exists():
            return []
        entries: list[LedgerEntry] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                entries.append(LedgerEntry.model_validate_json(line))
        return entries


class AuditLedger:
    """A hash-chained ledger over a pluggable store."""

    def __init__(
        self,
        store: LedgerStore | None = None,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = store or MemoryLedgerStore()
        self._clock = clock or (lambda: datetime.now(UTC))
        self._entries: list[LedgerEntry] = self._store.load()
        self._keys: dict[str, LedgerEntry] = {
            e.idempotency_key: e for e in self._entries if e.idempotency_key is not None
        }
        # The ledger is shared across concurrent audit sessions (FastAPI threadpool),
        # so the check-then-append must be atomic.
        self._lock = threading.RLock()

    @property
    def head_hash(self) -> str:
        return self._entries[-1].entry_hash if self._entries else GENESIS_HASH

    def __len__(self) -> int:
        return len(self._entries)

    def __bool__(self) -> bool:
        # A ledger is always a truthy object; without this, an *empty* ledger is
        # falsy via __len__, which silently breaks `ledger or default` patterns.
        return True

    def entries(self) -> list[LedgerEntry]:
        return list(self._entries)

    def append(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> tuple[LedgerEntry, bool]:
        """Append an entry. Returns ``(entry, created)``.

        If ``idempotency_key`` was already recorded, returns the *existing* entry
        with ``created=False`` and writes nothing — the caller must treat this as
        "already done, do not repeat the effect".
        """
        with self._lock:
            if idempotency_key is not None and idempotency_key in self._keys:
                return self._keys[idempotency_key], False

            timestamp = self._clock()
            seq = len(self._entries)
            prev_hash = self.head_hash
            entry = LedgerEntry(
                seq=seq,
                prev_hash=prev_hash,
                timestamp=timestamp,
                event_type=event_type,
                idempotency_key=idempotency_key,
                payload=payload,
                entry_hash=_hash_entry(
                    prev_hash=prev_hash,
                    seq=seq,
                    timestamp=timestamp,
                    event_type=event_type,
                    idempotency_key=idempotency_key,
                    payload=payload,
                ),
            )
            self._store.append(entry)
            self._entries.append(entry)
            if idempotency_key is not None:
                self._keys[idempotency_key] = entry
        return entry, True

    def seen(self, idempotency_key: str) -> bool:
        return idempotency_key in self._keys

    def verify_chain(self) -> int | None:
        """Return the seq of the first broken entry, or ``None`` if intact."""
        prev = GENESIS_HASH
        for index, entry in enumerate(self._entries):
            if entry.seq != index or entry.prev_hash != prev:
                return entry.seq
            if entry.recompute_hash() != entry.entry_hash:
                return entry.seq
            prev = entry.entry_hash
        return None

    def assert_intact(self) -> None:
        broken = self.verify_chain()
        if broken is not None:
            raise LedgerError(f"audit ledger chain broken at seq={broken}")


def replay(entries: Iterable[LedgerEntry]) -> AuditLedger:
    """Rebuild an in-memory ledger from persisted entries (post-restart)."""
    store = MemoryLedgerStore()
    for entry in entries:
        store.append(entry)
    return AuditLedger(store)
