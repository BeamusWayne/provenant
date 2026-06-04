"""API view models — the wire boundary.

Two rules shape these DTOs:

* **Money crosses the wire as a string.** Every monetary field is ``str`` so a
  client never re-parses a Decimal through a float. Exactness end to end.
* **The display contract is applied here.** Findings are resolved through
  :func:`~provenant.domain.findings.FindingsReport.present`, so a figure reaches
  the client as ``verified`` (with a receipt id) or ``quarantined`` (with a
  reason) — there is no path for a bare, un-receipted number to escape.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from provenant.core.display_contract import PresentedFigure, VerifiedFigure
from provenant.core.receipts import ProofReceipt, ReceiptSigner
from provenant.domain.casefile import CaseFile, Cell
from provenant.graph.state import AuditState
from provenant.verify.verifier import Verdict, VerificationReport

__all__ = [
    "AuditView",
    "FigureView",
    "ReceiptView",
    "build_audit_view",
    "build_receipt_view",
]


class FigureView(BaseModel):
    status: Literal["verified", "quarantined"]
    display: str | None = None
    value: str | None = None
    receipt_id: str | None = None
    formula_id: str | None = None
    reason: str | None = None


class CitationView(BaseModel):
    rule_id: str
    pack: str
    pack_version: str
    title: str
    source: str


class FindingView(BaseModel):
    finding_id: str
    type: str
    severity: str
    title: str
    explanation: str
    line_ids: list[str]
    claimed_value: str | None
    claimed_span_id: str | None
    correct: FigureView | None
    delta: FigureView | None
    citation: CitationView | None
    verdict: str | None


class CellView(BaseModel):
    raw: str
    value: str | None
    confidence: float
    span_id: str
    locator: str


class LineItemView(BaseModel):
    line_id: str
    code: str | None
    description: str
    qty: CellView
    unit_price: CellView
    amount: CellView
    service_date: str | None


class CaseFileView(BaseModel):
    case_id: str
    doc_id: str
    doc_type: str
    currency: str
    line_items: list[LineItemView]
    subtotal: CellView | None
    tax: CellView | None
    total: CellView | None


class TimelineEventView(BaseModel):
    seq: int
    node: str
    kind: str
    summary: str
    data: dict[str, object]


class ClarifyView(BaseModel):
    span_id: str
    locator: str
    raw: str
    question: str


class PendingView(BaseModel):
    kind: str
    message: str
    clarify: ClarifyView | None


class LetterView(BaseModel):
    subject: str
    body: str
    cited_receipt_ids: list[str]
    disputed_total_display: str | None
    included_finding_ids: list[str]
    excluded_finding_ids: list[str]


class VerificationView(BaseModel):
    book_intact: bool
    supported: int
    needs_human: int
    quarantined: int
    total_supported: bool


class ReceiptInputView(BaseModel):
    name: str
    value: str
    origin: str
    source_span_id: str | None
    derived_from_receipt_id: str | None


class ReceiptView(BaseModel):
    receipt_id: str
    formula_id: str
    formula_expr: str
    inputs: list[ReceiptInputView]
    output: str
    unit: str
    created_at: str
    key_id: str
    signature: str
    verified: bool


class AuditView(BaseModel):
    thread_id: str
    case_id: str
    status: str
    provider_name: str
    casefile: CaseFileView | None
    findings: list[FindingView]
    total_overcharge: FigureView | None
    verification: VerificationView | None
    guardrail_events: list[dict[str, object]]
    timeline: list[TimelineEventView]
    pending: PendingView | None
    letter: LetterView | None
    cost: dict[str, object]
    dispatched: bool
    error: str | None


def _figure_view(figure: PresentedFigure | None) -> FigureView | None:
    if figure is None:
        return None
    if isinstance(figure, VerifiedFigure):
        return FigureView(
            status="verified",
            display=figure.display,
            value=str(figure.value),
            receipt_id=figure.receipt_id,
            formula_id=figure.formula_id,
        )
    return FigureView(
        status="quarantined",
        value=str(figure.claimed_value) if figure.claimed_value is not None else None,
        reason=figure.reason,
    )


def _cell_view(cell: Cell | None) -> CellView | None:
    if cell is None:
        return None
    return CellView(
        raw=cell.raw,
        value=str(cell.value) if cell.value is not None else None,
        confidence=cell.confidence,
        span_id=cell.span.span_id,
        locator=cell.span.locator,
    )


def _casefile_view(casefile: CaseFile | None) -> CaseFileView | None:
    if casefile is None:
        return None
    return CaseFileView(
        case_id=casefile.case_id,
        doc_id=casefile.doc_id,
        doc_type=casefile.doc_type,
        currency=casefile.currency,
        line_items=[
            LineItemView(
                line_id=li.line_id,
                code=li.code,
                description=li.description,
                qty=_require(_cell_view(li.qty)),
                unit_price=_require(_cell_view(li.unit_price)),
                amount=_require(_cell_view(li.amount)),
                service_date=li.service_date,
            )
            for li in casefile.line_items
        ],
        subtotal=_cell_view(casefile.claimed_subtotal),
        tax=_cell_view(casefile.claimed_tax),
        total=_cell_view(casefile.claimed_total),
    )


def _require(cell: CellView | None) -> CellView:
    assert cell is not None  # line-item cells are always present
    return cell


def _verdict_map(verification: VerificationReport | None) -> dict[str, Verdict]:
    if verification is None:
        return {}
    return {v.finding_id: v.verdict for v in verification.verdicts}


def build_audit_view(state: AuditState, signer: ReceiptSigner) -> AuditView:
    book = state.rebuild_book(signer)
    verdicts = _verdict_map(state.verification)

    findings: list[FindingView] = []
    total: FigureView | None = None
    if state.findings is not None:
        for presented in state.findings.present(book):
            findings.append(
                FindingView(
                    finding_id=presented.finding_id,
                    type=presented.type,
                    severity=presented.severity,
                    title=presented.title,
                    explanation=presented.explanation,
                    line_ids=list(presented.line_ids),
                    claimed_value=(
                        str(presented.claimed_value)
                        if presented.claimed_value is not None
                        else None
                    ),
                    claimed_span_id=presented.claimed_span_id,
                    correct=_figure_view(presented.correct),
                    delta=_figure_view(presented.delta),
                    citation=(
                        CitationView(**presented.citation.model_dump())
                        if presented.citation
                        else None
                    ),
                    verdict=verdicts.get(presented.finding_id),
                )
            )
        total = _figure_view(state.findings.present_total(book))

    verification_view = None
    if state.verification is not None:
        verification_view = VerificationView(
            book_intact=state.verification.book_intact,
            supported=len(state.verification.supported),
            needs_human=len(state.verification.needs_human),
            quarantined=len(state.verification.quarantined),
            total_supported=state.verification.total_supported,
        )

    pending_view = None
    if state.pending is not None:
        pending_view = PendingView(
            kind=state.pending.kind,
            message=state.pending.message,
            clarify=(
                ClarifyView(**state.pending.clarify.model_dump())
                if state.pending.clarify
                else None
            ),
        )

    letter_view = None
    if state.letter is not None:
        letter_view = LetterView(
            subject=state.letter.subject,
            body=state.letter.body,
            cited_receipt_ids=list(state.letter.cited_receipt_ids),
            disputed_total_display=state.letter.disputed_total_display,
            included_finding_ids=list(state.letter.included_finding_ids),
            excluded_finding_ids=list(state.letter.excluded_finding_ids),
        )

    return AuditView(
        thread_id=state.thread_id,
        case_id=state.case_id,
        status=state.status,
        provider_name=state.provider_name,
        casefile=_casefile_view(state.casefile),
        findings=findings,
        total_overcharge=total,
        verification=verification_view,
        guardrail_events=list(state.guardrail_events),
        timeline=[
            TimelineEventView(seq=e.seq, node=e.node, kind=e.kind, summary=e.summary, data=e.data)
            for e in state.events
        ],
        pending=pending_view,
        letter=letter_view,
        cost=state.cost,
        dispatched=state.dispatched,
        error=state.error,
    )


def build_receipt_view(receipt: ProofReceipt, signer: ReceiptSigner) -> ReceiptView:
    return ReceiptView(
        receipt_id=receipt.receipt_id,
        formula_id=receipt.formula_id,
        formula_expr=receipt.formula_expr,
        inputs=[
            ReceiptInputView(
                name=i.name,
                value=str(i.value),
                origin=i.origin,
                source_span_id=i.source_span_id,
                derived_from_receipt_id=i.derived_from_receipt_id,
            )
            for i in receipt.inputs
        ],
        output=str(receipt.output),
        unit=receipt.unit,
        created_at=receipt.created_at.isoformat(),
        key_id=receipt.key_id,
        signature=receipt.signature,
        verified=signer.verify(receipt),
    )
