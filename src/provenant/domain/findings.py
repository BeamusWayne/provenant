"""Findings — what the audit concludes, with every number receipt-backed.

A :class:`Finding` never stores a bare result number. It stores *receipt ids*
(for the recomputed-correct amount and the overcharge delta) and the *source
span* of what the bill claimed. At serialization time those ids are resolved
through the display contract, so a finding whose receipts are missing or invalid
degrades to a quarantined figure instead of a confident assertion.

The ``claimed`` value is deliberately *not* receipt-backed: it is a quote of the
document ("the bill says $100"), shown with its source span, not a number
Provenant is vouching for. Only what Provenant *derives* carries a receipt.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from provenant.core.display_contract import PresentedFigure, present
from provenant.core.receipts import ReceiptBook

__all__ = [
    "Finding",
    "FindingType",
    "FindingsReport",
    "PresentedFinding",
    "RuleCitation",
    "Severity",
]

FindingType = Literal[
    "line_math_error",
    "duplicate_charge",
    "unbundling_violation",
    "total_mismatch",
    "tax_error",
    "quantity_anomaly",
]

Severity = Literal["info", "warning", "error"]


class RuleCitation(BaseModel):
    """A click-through citation into a versioned rule pack."""

    model_config = ConfigDict(frozen=True)

    rule_id: str
    pack: str
    pack_version: str
    title: str
    source: str = Field(description="Where the rule comes from, e.g. 'CMS NCCI 2026Q2'.")


class Finding(BaseModel):
    """One detected problem. Numbers are stored as receipt ids, resolved later."""

    model_config = ConfigDict(frozen=True)

    finding_id: str
    type: FindingType
    severity: Severity
    title: str
    explanation: str
    line_ids: tuple[str, ...] = Field(default_factory=tuple)

    claimed_value: Decimal | None = Field(
        default=None, description="What the bill claims (a document quote, not our assertion)."
    )
    claimed_span_id: str | None = None
    correct_receipt_id: str | None = Field(
        default=None, description="Receipt for the recomputed-correct amount."
    )
    delta_receipt_id: str | None = Field(
        default=None, description="Receipt for the overcharge delta (claimed - correct)."
    )
    citation: RuleCitation | None = None


class PresentedFinding(BaseModel):
    """A finding with its numbers resolved through the display contract."""

    model_config = ConfigDict(frozen=True)

    finding_id: str
    type: FindingType
    severity: Severity
    title: str
    explanation: str
    line_ids: tuple[str, ...]
    claimed_value: Decimal | None
    claimed_span_id: str | None
    correct: PresentedFigure | None
    delta: PresentedFigure | None
    citation: RuleCitation | None


class FindingsReport(BaseModel):
    """The full set of findings for a case, plus the receipt-backed grand total."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    findings: tuple[Finding, ...] = Field(default_factory=tuple)
    total_overcharge_receipt_id: str | None = None

    def present(self, book: ReceiptBook) -> tuple[PresentedFinding, ...]:
        return tuple(self._present_one(f, book) for f in self.findings)

    @staticmethod
    def _present_one(f: Finding, book: ReceiptBook) -> PresentedFinding:
        return PresentedFinding(
            finding_id=f.finding_id,
            type=f.type,
            severity=f.severity,
            title=f.title,
            explanation=f.explanation,
            line_ids=f.line_ids,
            claimed_value=f.claimed_value,
            claimed_span_id=f.claimed_span_id,
            correct=present(f.correct_receipt_id, book) if f.correct_receipt_id else None,
            delta=present(f.delta_receipt_id, book) if f.delta_receipt_id else None,
            citation=f.citation,
        )

    def present_total(self, book: ReceiptBook) -> PresentedFigure | None:
        if self.total_overcharge_receipt_id is None:
            return None
        return present(self.total_overcharge_receipt_id, book)
