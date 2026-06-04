"""The audit graph's nodes.

Each node is a pure function ``(state, deps) -> AuditState``: it reads the current
state, does one unit of work (calling the deterministic engine, the guardrails, or
the fenced LLM ops), appends timeline events, writes an audit-ledger entry, and
returns a *new* state. The orchestrator (:mod:`provenant.graph.audit_graph`)
sequences them and checkpoints between each, so any node can be the resume point.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from provenant.core.compute import ComputeEngine
from provenant.core.ledger import AuditLedger
from provenant.domain.casefile import CaseFile, Cell, LineItem
from provenant.extract.extractor import extract, raw_text
from provenant.graph.state import (
    AuditState,
    AuditStatus,
    ClarifyRequest,
    InterruptKind,
    PendingInterrupt,
)
from provenant.guardrails import pre_llm_scan, validate_dispatch
from provenant.llm.base import LLMClient
from provenant.llm.budget import SessionBudget
from provenant.llm.ops import clarify_question, draft_dispute_letter
from provenant.obs.tracing import record_faithfulness, score_faithfulness
from provenant.rules.base import RulePack
from provenant.rules.runner import run_audit
from provenant.verify.verifier import verify_report

__all__ = ["AuditDeps", "apply_clarifications", "node_audit", "node_draft", "node_finalize",
           "node_guardrail_and_extract", "node_verify"]


@dataclass(slots=True)
class AuditDeps:
    engine: ComputeEngine
    llm: LLMClient
    packs: tuple[RulePack, ...]
    ledger: AuditLedger
    budget: SessionBudget
    tolerance: Decimal
    clarify_threshold: float = 1.0
    faithfulness_threshold: float = 0.98


def _resolve_cell(cell: Cell, clarifications: dict[str, str]) -> Cell:
    corrected = clarifications.get(cell.span.span_id)
    if corrected is None:
        return cell
    from provenant.core.money import D, MoneyError

    try:
        value = D(corrected)
    except MoneyError:
        return cell
    return cell.model_copy(
        update={
            "raw": corrected,
            "value": value,
            "confidence": 1.0,
            "span": cell.span.model_copy(update={"text": corrected, "confidence": 1.0}),
        }
    )


def apply_clarifications(casefile: CaseFile, clarifications: dict[str, str]) -> CaseFile:
    """Return a new case file with clarified cells corrected and confidence restored."""
    if not clarifications:
        return casefile
    new_lines = tuple(
        LineItem(
            line_id=li.line_id,
            description=li.description,
            code=li.code,
            qty=_resolve_cell(li.qty, clarifications),
            unit_price=_resolve_cell(li.unit_price, clarifications),
            amount=_resolve_cell(li.amount, clarifications),
            service_date=li.service_date,
        )
        for li in casefile.line_items
    )
    return casefile.model_copy(
        update={
            "line_items": new_lines,
            "claimed_subtotal": _opt(casefile.claimed_subtotal, clarifications),
            "claimed_tax": _opt(casefile.claimed_tax, clarifications),
            "claimed_total": _opt(casefile.claimed_total, clarifications),
        }
    )


def _opt(cell: Cell | None, clarifications: dict[str, str]) -> Cell | None:
    return _resolve_cell(cell, clarifications) if cell is not None else None


def node_guardrail_and_extract(state: AuditState, deps: AuditDeps) -> AuditState:
    """Screen untrusted input, extract, and decide whether to clarify or proceed."""
    scan = pre_llm_scan(raw_text(state.upload))
    guardrail_events = tuple(v.to_event() for v in scan.verdicts() if not v.passed)
    deps.ledger.append(
        "guardrail.scan",
        {"injection_blocked": scan.injection.blocked, "pii_action": scan.pii.action},
        idempotency_key=f"{state.thread_id}:guardrail",  # scan once even across clarify re-entry
    )
    state = state.model_copy(update={"guardrail_events": guardrail_events})
    if scan.injection.blocked:
        state = state.with_event(
            "guardrail",
            "blocked",
            "Prompt injection blocked (OWASP LLM01) — audit proceeds on the bill data only",
            owasp="LLM01",
            rules=[h.rule for h in scan.injection.hits],
        )
    else:
        state = state.with_event("guardrail", "ok", "Input screened — no injection detected")
    if scan.pii.action == "flag":
        state = state.with_event(
            "guardrail", "pii", "PII redacted before any model use (OWASP LLM02)"
        )

    casefile = apply_clarifications(
        extract(state.upload, case_id=state.case_id), state.clarifications
    )
    deps.ledger.append("extract", {"lines": len(casefile.line_items)})
    state = state.model_copy(update={"casefile": casefile})
    state = state.with_event(
        "extract",
        "ok",
        f"Extracted {len(casefile.line_items)} line items",
        lines=len(casefile.line_items),
    )

    low_conf = casefile.low_confidence_cells(threshold=deps.clarify_threshold)
    if low_conf:
        cell = low_conf[0]
        request = ClarifyRequest(
            span_id=cell.span.span_id,
            locator=cell.span.locator,
            raw=cell.raw,
            question=clarify_question(cell),
        )
        deps.ledger.append("clarify.request", {"span_id": cell.span.span_id})
        state = state.with_event(
            "clarify",
            "interrupt",
            f"Low-confidence value at {cell.span.locator}",
            span_id=cell.span.span_id,
        )
        return state.model_copy(
            update={
                "status": AuditStatus.AWAITING_CLARIFICATION,
                "pending": PendingInterrupt(
                    kind=InterruptKind.CLARIFY, message=request.question, clarify=request
                ),
            }
        )
    return state.model_copy(update={"status": AuditStatus.AUDITING, "pending": None})


def node_audit(state: AuditState, deps: AuditDeps) -> AuditState:
    assert state.casefile is not None
    result = run_audit(state.casefile, deps.engine, deps.packs, tolerance=deps.tolerance)
    deps.ledger.append(
        "audit",
        {"findings": len(result.report.findings), "checks": list(result.checks_run)},
    )
    state = state.model_copy(
        update={"receipts": tuple(result.book), "findings": result.report}
    )
    for finding in result.report.findings:
        state = state.with_event(
            "audit",
            "finding",
            finding.title,
            finding_type=finding.type,
            finding_id=finding.finding_id,
        )
    return state


def node_verify(state: AuditState, deps: AuditDeps) -> AuditState:
    assert state.findings is not None
    book = state.rebuild_book(deps.engine.signer)
    verification = verify_report(state.findings, book)
    # Close the observe -> eval loop: score numeric faithfulness and fire the
    # regression alert (OTel span + log) when it dips below the threshold.
    score = score_faithfulness(verification)
    alert = record_faithfulness(score, threshold=deps.faithfulness_threshold)
    deps.ledger.append(
        "verify",
        {
            "book_intact": verification.book_intact,
            "supported": len(verification.supported),
            "quarantined": len(verification.quarantined),
            "faithfulness": round(score, 4),
            "faithfulness_alert": alert,
        },
    )
    state = state.model_copy(update={"verification": verification})
    return state.with_event(
        "verify",
        "ok",
        f"{len(verification.supported)} supported, {len(verification.needs_human)} need review, "
        f"{len(verification.quarantined)} quarantined",
        book_intact=verification.book_intact,
        supported=len(verification.supported),
        needs_human=len(verification.needs_human),
        quarantined=len(verification.quarantined),
        faithfulness=round(score, 4),
        faithfulness_alert=alert,
    )


def node_draft(state: AuditState, deps: AuditDeps) -> AuditState:
    assert state.findings is not None
    book = state.rebuild_book(deps.engine.signer)
    letter = draft_dispute_letter(
        state.findings, book, provider_name=state.provider_name, llm=deps.llm
    )
    deps.ledger.append("draft", {"cited": list(letter.cited_receipt_ids)})
    state = state.model_copy(
        update={
            "letter": letter,
            "status": AuditStatus.AWAITING_APPROVAL,
            "pending": PendingInterrupt(
                kind=InterruptKind.APPROVAL,
                message="Approve exporting this dispute letter for you to send?",
            ),
        }
    )
    return state.with_event("draft", "ok", "Drafted dispute letter — awaiting your approval")


def node_finalize(state: AuditState, deps: AuditDeps) -> AuditState:
    assert state.letter is not None
    if not state.approved:
        deps.ledger.append("dispatch.declined", {"case": state.case_id, "reason": "user declined"})
        return state.model_copy(
            update={"status": AuditStatus.DISPUTE_DECLINED, "pending": None}
        ).with_event("finalize", "declined", "You declined to export. Nothing was dispatched.")

    # The guardrail is the authority — driven by the real approval + channel, and it
    # gates dispatch even on a 'flag' (e.g. a letter with no proven receipts), which
    # the old `if verdict.blocked` branch silently let through.
    verdict = validate_dispatch(state.letter, approved=state.approved, mode="export")
    if not verdict.passed:
        reason = verdict.hits[0].detail if verdict.hits else "dispatch not permitted"
        if verdict.blocked:
            deps.ledger.append("dispatch.blocked", {"case": state.case_id, "reason": reason})
            return state.model_copy(
                update={"status": AuditStatus.FAILED, "error": reason, "pending": None}
            ).with_event("finalize", "failed", f"Dispatch blocked — {reason}")
        deps.ledger.append("dispatch.declined", {"case": state.case_id, "reason": reason})
        return state.model_copy(
            update={"status": AuditStatus.DISPUTE_DECLINED, "pending": None}
        ).with_event("finalize", "declined", f"Nothing dispatched — {reason}")

    key = f"{state.thread_id}:dispatch"
    _, created = deps.ledger.append(
        "dispatch",
        {"subject": state.letter.subject, "cited": list(state.letter.cited_receipt_ids)},
        idempotency_key=key,
    )
    summary = "Letter exported for sending" if created else "Already dispatched (idempotent skip)"
    return state.model_copy(
        update={"status": AuditStatus.COMPLETED, "pending": None, "dispatched": True}
    ).with_event("finalize", "completed", summary, idempotent_skip=not created)
