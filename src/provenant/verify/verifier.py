"""The independent Verifier.

The checks that produced the findings are not trusted to vouch for themselves.
The Verifier re-derives a verdict for every finding *from the receipts*, through
the same display contract the UI uses, so a finding only survives if its numbers
are cryptographically backed. It deliberately does **not** ask an LLM — a number's
correctness is checkable, not a matter of opinion.

It draws the honest line the product depends on:

* **SUPPORTED** — an arithmetic finding (line math, duplicate, total) whose delta
  is receipt-verified *and the whole book is intact*. The overcharge is proven.
* **NEEDS_HUMAN** — a rule-dependent finding (unbundling, tax) whose delta is
  receipt-verified. The *arithmetic* is proven, but whether the rule truly applies
  is a judgment call, surfaced for review rather than asserted.
* **QUARANTINED** — any finding whose delta is missing or fails verification, *or
  any finding at all once the receipt book's integrity check fails*. A tampered
  book is exactly the signal this system claims to catch, so it taints every
  verdict, not just the altered receipt's.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from provenant.core.display_contract import VerifiedFigure
from provenant.core.receipts import ReceiptBook
from provenant.domain.findings import Finding, FindingsReport

__all__ = ["FindingVerdict", "Verdict", "VerificationReport", "verify_report"]

_ARITHMETIC_TYPES = frozenset({"line_math_error", "duplicate_charge", "total_mismatch"})


class Verdict(StrEnum):
    SUPPORTED = "supported"
    NEEDS_HUMAN = "needs_human"
    QUARANTINED = "quarantined"


class FindingVerdict(BaseModel):
    model_config = ConfigDict(frozen=True)

    finding_id: str
    verdict: Verdict
    reason: str


class VerificationReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    book_intact: bool
    verdicts: tuple[FindingVerdict, ...]
    total_supported: bool

    @property
    def supported(self) -> tuple[FindingVerdict, ...]:
        return tuple(v for v in self.verdicts if v.verdict == Verdict.SUPPORTED)

    @property
    def quarantined(self) -> tuple[FindingVerdict, ...]:
        return tuple(v for v in self.verdicts if v.verdict == Verdict.QUARANTINED)

    @property
    def needs_human(self) -> tuple[FindingVerdict, ...]:
        return tuple(v for v in self.verdicts if v.verdict == Verdict.NEEDS_HUMAN)


def verify_report(report: FindingsReport, book: ReceiptBook) -> VerificationReport:
    book_intact = book.verify_all()
    verdicts = tuple(_verify_finding(f, book, book_intact=book_intact) for f in report.findings)
    total = report.present_total(book)
    total_supported = isinstance(total, VerifiedFigure) and book_intact
    return VerificationReport(
        book_intact=book_intact, verdicts=verdicts, total_supported=total_supported
    )


def _verify_finding(finding: Finding, book: ReceiptBook, *, book_intact: bool) -> FindingVerdict:
    if not book_intact:
        return FindingVerdict(
            finding_id=finding.finding_id,
            verdict=Verdict.QUARANTINED,
            reason="receipt book failed integrity check",
        )
    presented = FindingsReport.present_one(finding, book)  # display-contract resolution
    delta = presented.delta
    if not isinstance(delta, VerifiedFigure):
        reason = delta.reason if delta is not None else "finding carries no delta receipt"
        return FindingVerdict(
            finding_id=finding.finding_id, verdict=Verdict.QUARANTINED, reason=reason
        )
    if finding.type in _ARITHMETIC_TYPES:
        return FindingVerdict(
            finding_id=finding.finding_id,
            verdict=Verdict.SUPPORTED,
            reason=f"delta {delta.display} backed by receipt {delta.receipt_id}",
        )
    return FindingVerdict(
        finding_id=finding.finding_id,
        verdict=Verdict.NEEDS_HUMAN,
        reason=(
            f"arithmetic proven ({delta.display}, receipt {delta.receipt_id}); "
            "rule application needs human review"
        ),
    )
