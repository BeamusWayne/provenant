"""End-to-end durable graph: interrupts, resume, and crash-and-resume."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.compute import ComputeEngine
from provenant.core.ledger import AuditLedger, JsonlLedgerStore, MemoryLedgerStore
from provenant.core.receipts import ReceiptSigner, SigningKey
from provenant.extract.synthetic import bench_suite, demo_bill
from provenant.graph.audit_graph import AuditGraph
from provenant.graph.checkpoint import MemoryCheckpointer, SqliteCheckpointer
from provenant.graph.nodes import AuditDeps
from provenant.graph.state import AuditStatus, InterruptKind
from provenant.llm.budget import SessionBudget
from provenant.llm.gateway import LLMGateway
from provenant.llm.stub import ReplayProvider
from provenant.rules.registry import load_packs

pytestmark = pytest.mark.e2e

_KEY = "cd" * 32


def make_deps(*, ledger: AuditLedger | None = None) -> AuditDeps:
    signer = ReceiptSigner(SigningKey.from_hex(_KEY))
    budget = SessionBudget(max_cost_usd=Decimal("0.50"), max_tokens=200_000)
    return AuditDeps(
        engine=ComputeEngine(signer),
        llm=LLMGateway(ReplayProvider(), budget),
        packs=load_packs(["universal", "medical_ncci"]),
        ledger=ledger if ledger is not None else AuditLedger(MemoryLedgerStore()),
        budget=budget,
        tolerance=Decimal("0.005"),
    )


def _bench(name: str):  # type: ignore[no-untyped-def]
    return next(c for c in bench_suite() if c.name == name)


def test_full_run_to_approval_and_complete() -> None:
    deps = make_deps()
    graph = AuditGraph(deps, MemoryCheckpointer())
    state = graph.start(
        thread_id="t1", case_id="c1", upload=demo_bill().upload, provider_name="Lakeside"
    )
    assert state.status == AuditStatus.AWAITING_APPROVAL
    assert state.pending is not None and state.pending.kind == InterruptKind.APPROVAL
    assert state.findings is not None and len(state.findings.findings) >= 3
    assert state.rebuild_book(deps.engine.signer).verify_all()
    assert float(state.cost["spent_usd"]) > 0  # LLM drafting charged the budget

    final = graph.resume("t1", approved=True)
    assert final.status == AuditStatus.COMPLETED
    assert final.dispatched is True
    assert deps.ledger.verify_chain() is None


def test_clean_bill_approve_declines_no_dispute() -> None:
    # A clean bill yields no proven findings, so an approved letter cites nothing —
    # the dispatch guard must decline rather than export an empty dispute.
    deps = make_deps()
    graph = AuditGraph(deps, MemoryCheckpointer())
    graph.start(thread_id="tclean", case_id="cclean", upload=_bench("clean").upload)
    final = graph.resume("tclean", approved=True)
    assert final.status == AuditStatus.DISPUTE_DECLINED
    assert final.dispatched is False
    assert not any(e.event_type == "dispatch" for e in deps.ledger.entries())


def test_decline_does_not_dispatch() -> None:
    deps = make_deps()
    graph = AuditGraph(deps, MemoryCheckpointer())
    graph.start(thread_id="t2", case_id="c2", upload=demo_bill().upload)
    final = graph.resume("t2", approved=False)
    assert final.status == AuditStatus.DISPUTE_DECLINED
    assert final.dispatched is False
    assert not any(e.event_type == "dispatch" for e in deps.ledger.entries())


def test_clarify_interrupt_then_resume() -> None:
    deps = make_deps()
    graph = AuditGraph(deps, MemoryCheckpointer())
    state = graph.start(thread_id="t3", case_id="c3", upload=_bench("clarify_garble").upload)
    assert state.status == AuditStatus.AWAITING_CLARIFICATION
    assert state.pending is not None and state.pending.clarify is not None
    assert state.pending.clarify.span_id == "line:5:qty"

    resumed = graph.resume("t3", clarification="2")
    assert resumed.status == AuditStatus.AWAITING_APPROVAL  # corrected -> no math error


def test_injection_is_blocked_but_audit_proceeds() -> None:
    deps = make_deps()
    graph = AuditGraph(deps, MemoryCheckpointer())
    state = graph.start(thread_id="t4", case_id="c4", upload=_bench("injection_only").upload)
    assert any(e.kind == "blocked" for e in state.events)
    assert state.guardrail_events
    assert state.status == AuditStatus.AWAITING_APPROVAL  # proceeded despite the injection


def test_durable_crash_and_resume_is_idempotent(tmp_path) -> None:  # type: ignore[no-untyped-def]
    db = tmp_path / "cp.db"
    ledger_path = tmp_path / "ledger.jsonl"

    # Process 1: run until the approval gate, then "crash".
    deps1 = make_deps(ledger=AuditLedger(JsonlLedgerStore(ledger_path)))
    graph1 = AuditGraph(deps1, SqliteCheckpointer(db))
    s1 = graph1.start(thread_id="dz", case_id="cz", upload=demo_bill().upload)
    assert s1.status == AuditStatus.AWAITING_APPROVAL

    # Process 2: fresh objects, same stable key + same persisted stores.
    deps2 = make_deps(ledger=AuditLedger(JsonlLedgerStore(ledger_path)))
    graph2 = AuditGraph(deps2, SqliteCheckpointer(db))
    reloaded = graph2.load("dz")
    assert reloaded is not None and reloaded.status == AuditStatus.AWAITING_APPROVAL
    # Receipts created before the crash still verify under the reloaded key.
    assert reloaded.rebuild_book(deps2.engine.signer).verify_all()

    final = graph2.resume("dz", approved=True)
    assert final.status == AuditStatus.COMPLETED
    dispatched = [e for e in deps2.ledger.entries() if e.event_type == "dispatch"]
    assert len(dispatched) == 1

    # A second resume after completion is a no-op — no double dispatch.
    deps3 = make_deps(ledger=AuditLedger(JsonlLedgerStore(ledger_path)))
    graph3 = AuditGraph(deps3, SqliteCheckpointer(db))
    again = graph3.resume("dz")
    assert again.status == AuditStatus.COMPLETED
    redispatched = [e for e in deps3.ledger.entries() if e.event_type == "dispatch"]
    assert len(redispatched) == 1
