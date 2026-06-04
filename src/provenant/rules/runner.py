"""Run every active pack's checks over a case file and assemble the report.

This is the deterministic heart of the audit: it threads each check's receipts
into a single :class:`ReceiptBook` and derives the headline "total overcharge" as
a *receipt over receipts* — a sum whose operands are the individual finding
deltas, each itself a signed receipt. The grand total is therefore as provable as
its parts.

Double-count guard: ``total_mismatch`` deltas are excluded from the headline
total because a wrong document total is usually a *consequence* of the per-line
errors already counted. It is still reported as an independent cross-check.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from provenant.core.compute import ComputeEngine, Operand
from provenant.core.receipts import ReceiptBook
from provenant.domain.casefile import CaseFile
from provenant.domain.findings import Finding, FindingsReport
from provenant.rules.base import AuditContext, RulePack

__all__ = ["AuditResult", "run_audit"]

_TOTALED_TYPES = frozenset(
    {"line_math_error", "duplicate_charge", "unbundling_violation", "tax_error"}
)


@dataclass(frozen=True, slots=True)
class AuditResult:
    report: FindingsReport
    book: ReceiptBook
    checks_run: tuple[str, ...]


def run_audit(
    casefile: CaseFile,
    engine: ComputeEngine,
    packs: tuple[RulePack, ...],
    *,
    tolerance: Decimal,
) -> AuditResult:
    ctx = AuditContext(casefile=casefile, engine=engine, tolerance=tolerance)
    book = engine.fresh_book()
    findings: list[Finding] = []
    checks_run: list[str] = []

    for pack in packs:
        for check in pack.checks():
            checks_run.append(check.id)
            output = check.run(ctx)
            for receipt in output.receipts:
                book = book.add(receipt)
            findings.extend(output.findings)

    total_receipt_id, book = _grand_total(findings, engine, book)
    report = FindingsReport(
        case_id=casefile.case_id,
        findings=tuple(findings),
        total_overcharge_receipt_id=total_receipt_id,
    )
    return AuditResult(report=report, book=book, checks_run=tuple(checks_run))


def _grand_total(
    findings: list[Finding], engine: ComputeEngine, book: ReceiptBook
) -> tuple[str | None, ReceiptBook]:
    """Sum the overcharge deltas into one receipt-backed grand total."""
    operands: list[Operand] = []
    index = 0
    for finding in findings:
        if finding.delta_receipt_id is None or finding.type not in _TOTALED_TYPES:
            continue
        receipt = book.get(finding.delta_receipt_id)
        if receipt is None:  # pragma: no cover - receipts were just added to the book
            continue
        operands.append(
            Operand(
                f"delta_{index}",
                receipt.output,
                origin="derived",
                derived_from_receipt_id=finding.delta_receipt_id,
            )
        )
        index += 1
    if not operands:
        return None, book
    total = engine.compute("sum", operands)
    return total.receipt_id, book.add(total.receipt)
