"""The audit ledger: hash-chaining, tamper detection, idempotency, durability."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from provenant.core.ledger import (
    GENESIS_HASH,
    AuditLedger,
    JsonlLedgerStore,
    MemoryLedgerStore,
    replay,
)


def test_append_chains_from_genesis(tick_clock: Callable[[], datetime]) -> None:
    ledger = AuditLedger(clock=tick_clock)
    e0, created0 = ledger.append("extract", {"doc": "bill-1"})
    e1, created1 = ledger.append("recompute", {"line": 14})
    assert created0 and created1
    assert e0.prev_hash == GENESIS_HASH
    assert e1.prev_hash == e0.entry_hash
    assert e1.seq == 1
    assert ledger.verify_chain() is None


def test_tamper_breaks_chain(tick_clock: Callable[[], datetime]) -> None:
    ledger = AuditLedger(clock=tick_clock)
    ledger.append("extract", {"doc": "bill-1"})
    ledger.append("recompute", {"line": 14})
    # Forge entry 0's payload while keeping its stored hash.
    forged = ledger._entries[0].model_copy(update={"payload": {"doc": "evil"}})
    ledger._entries[0] = forged
    assert ledger.verify_chain() == 0


def test_idempotency_key_dedupes(tick_clock: Callable[[], datetime]) -> None:
    ledger = AuditLedger(clock=tick_clock)
    first, created_first = ledger.append("dispatch", {"letter": "x"}, idempotency_key="send:case-1")
    second, created_second = ledger.append(
        "dispatch", {"letter": "x"}, idempotency_key="send:case-1"
    )
    assert created_first is True
    assert created_second is False
    assert second.entry_hash == first.entry_hash
    assert len(ledger) == 1  # the duplicate was not appended


def test_seen_guards_double_dispatch(tick_clock: Callable[[], datetime]) -> None:
    ledger = AuditLedger(clock=tick_clock)
    key = "send:case-7"
    assert ledger.seen(key) is False
    ledger.append("dispatch", {"to": "payer"}, idempotency_key=key)
    assert ledger.seen(key) is True


def test_durable_reload_preserves_chain_and_keys(
    tmp_runtime: str, tick_clock: Callable[[], datetime]
) -> None:
    path = f"{tmp_runtime}/ledger.jsonl"
    ledger = AuditLedger(JsonlLedgerStore(path), clock=tick_clock)
    ledger.append("extract", {"doc": "bill-1"})
    ledger.append("dispatch", {"letter": "y"}, idempotency_key="send:case-9")

    # Simulate a process restart: a fresh ledger over the same file.
    reloaded = AuditLedger(JsonlLedgerStore(path))
    assert len(reloaded) == 2
    assert reloaded.verify_chain() is None
    assert reloaded.seen("send:case-9") is True
    # And a post-restart re-dispatch is correctly suppressed.
    _, created = reloaded.append("dispatch", {"letter": "y"}, idempotency_key="send:case-9")
    assert created is False


def test_empty_ledger_is_truthy() -> None:
    # Without __bool__, __len__ makes an empty ledger falsy and breaks
    # `ledger or default` — a real footgun this guards against.
    assert bool(AuditLedger()) is True
    ledger = AuditLedger()
    ledger.append("x", {"n": 1})
    assert bool(ledger) is True


def test_replay_rebuilds_intact_ledger(tick_clock: Callable[[], datetime]) -> None:
    source = AuditLedger(MemoryLedgerStore(), clock=tick_clock)
    source.append("a", {"n": 1})
    source.append("b", {"n": 2})
    rebuilt = replay(source.entries())
    assert len(rebuilt) == 2
    assert rebuilt.verify_chain() is None
    assert rebuilt.head_hash == source.head_hash
