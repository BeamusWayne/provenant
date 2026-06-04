"""Universal checks — arithmetic faults that exist on *any* itemized bill, in any
country or currency. No domain rules, just the math the document claims about
itself, re-derived with receipts.

* :class:`LineMathCheck` — does ``qty * unit_price`` equal the printed amount?
* :class:`TotalReconcileCheck` — do the lines sum to the printed total?
* :class:`DuplicateChargeCheck` — is the same charge billed more than once?

Each fires a :class:`Finding` whose ``correct`` and ``delta`` are receipt ids, so
the overcharge is provable, not asserted.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from provenant.core.compute import Operand
from provenant.domain.findings import Finding
from provenant.rules.base import AuditContext, CheckOutput

if TYPE_CHECKING:
    from provenant.core.receipts import ProofReceipt
    from provenant.domain.casefile import LineItem

_PACK = "universal"
_VERSION = "2026.06.0"


def _finding_id(kind: str, *parts: str) -> str:
    return "-".join((kind, *parts))


def _has_numbers(li: LineItem) -> bool:
    return (
        li.qty.value is not None
        and li.unit_price.value is not None
        and li.amount.value is not None
    )


class LineMathCheck:
    id = "universal.line_math"
    finding_type = "line_math_error"

    def run(self, ctx: AuditContext) -> CheckOutput:
        findings: list[Finding] = []
        receipts: list[ProofReceipt] = []
        tolerance: Decimal = ctx.tolerance
        for li in ctx.casefile.line_items:
            if not _has_numbers(li):
                continue
            assert li.qty.value is not None and li.unit_price.value is not None
            assert li.amount.value is not None
            correct = ctx.engine.compute(
                "line_total",
                [
                    Operand("qty", li.qty.value, source_span_id=li.qty.span.span_id),
                    Operand(
                        "unit_price",
                        li.unit_price.value,
                        source_span_id=li.unit_price.span.span_id,
                    ),
                ],
            )
            claimed = li.amount.value
            if abs(claimed - correct.value) <= tolerance:
                continue
            delta = ctx.engine.compute(
                "difference",
                [
                    Operand("minuend", claimed, source_span_id=li.amount.span.span_id),
                    Operand(
                        "subtrahend",
                        correct.value,
                        origin="derived",
                        derived_from_receipt_id=correct.receipt_id,
                    ),
                ],
            )
            receipts.extend((correct.receipt, delta.receipt))
            findings.append(
                Finding(
                    finding_id=_finding_id("line_math", li.line_id),
                    type="line_math_error",
                    severity="error",
                    title=f"Line {li.line_id}: amount does not equal qty × unit price",
                    explanation=(
                        f"The bill lists {li.description!r} at qty {li.qty.value} × "
                        f"{li.unit_price.value} but charges {claimed}. "
                        f"The arithmetic gives {correct.value}."
                    ),
                    line_ids=(li.line_id,),
                    claimed_value=claimed,
                    claimed_span_id=li.amount.span.span_id,
                    correct_receipt_id=correct.receipt_id,
                    delta_receipt_id=delta.receipt_id,
                )
            )
        return CheckOutput(tuple(findings), tuple(receipts))


class TotalReconcileCheck:
    id = "universal.total_reconcile"
    finding_type = "total_mismatch"

    def run(self, ctx: AuditContext) -> CheckOutput:
        case = ctx.casefile
        if case.claimed_total is None or case.claimed_total.value is None:
            return CheckOutput.empty()
        lines = [li for li in case.line_items if _has_numbers(li)]
        if not lines:
            return CheckOutput.empty()

        # Correct total = sum of each line's recomputed (qty × unit_price).
        line_receipts = []
        for li in lines:
            assert li.qty.value is not None and li.unit_price.value is not None
            line_receipts.append(
                ctx.engine.compute(
                    "line_total",
                    [
                        Operand("qty", li.qty.value, source_span_id=li.qty.span.span_id),
                        Operand(
                            "unit_price",
                            li.unit_price.value,
                            source_span_id=li.unit_price.span.span_id,
                        ),
                    ],
                )
            )
        correct_total = ctx.engine.compute(
            "sum",
            [
                Operand(
                    f"line_{i}",
                    r.value,
                    origin="derived",
                    derived_from_receipt_id=r.receipt_id,
                )
                for i, r in enumerate(line_receipts)
            ],
        )
        claimed_total = case.claimed_total.value
        receipts: list[ProofReceipt] = [r.receipt for r in line_receipts]
        receipts.append(correct_total.receipt)
        if abs(claimed_total - correct_total.value) <= ctx.tolerance:
            return CheckOutput.empty()
        delta = ctx.engine.compute(
            "difference",
            [
                Operand(
                    "minuend", claimed_total, source_span_id=case.claimed_total.span.span_id
                ),
                Operand(
                    "subtrahend",
                    correct_total.value,
                    origin="derived",
                    derived_from_receipt_id=correct_total.receipt_id,
                ),
            ],
        )
        receipts.append(delta.receipt)
        return CheckOutput(
            (
                Finding(
                    finding_id=_finding_id("total_mismatch", case.case_id),
                    type="total_mismatch",
                    severity="error",
                    title="Bill total does not match the sum of its lines",
                    explanation=(
                        f"The bill totals {claimed_total} but its lines re-add to "
                        f"{correct_total.value}."
                    ),
                    claimed_value=claimed_total,
                    claimed_span_id=case.claimed_total.span.span_id,
                    correct_receipt_id=correct_total.receipt_id,
                    delta_receipt_id=delta.receipt_id,
                ),
            ),
            tuple(receipts),
        )


class DuplicateChargeCheck:
    id = "universal.duplicate"
    finding_type = "duplicate_charge"

    def run(self, ctx: AuditContext) -> CheckOutput:
        groups: dict[tuple[str, str | None, str], list[LineItem]] = {}
        for li in ctx.casefile.line_items:
            if li.amount.value is None:
                continue
            # Normalize so 100 and 100.00 (equal value, different formatting) group together.
            key = (li.description.strip().lower(), li.code, str(li.amount.value.normalize()))
            groups.setdefault(key, []).append(li)

        findings: list[Finding] = []
        receipts: list[ProofReceipt] = []
        for (_desc, _code, _amt), members in groups.items():
            if len(members) < 2:
                continue
            extras = members[1:]  # one copy is legitimate; the rest are duplicates
            delta = ctx.engine.compute(
                "sum",
                [
                    Operand(
                        f"dup_{i}",
                        li.amount.value,  # type: ignore[arg-type]  # guarded above
                        source_span_id=li.amount.span.span_id,
                    )
                    for i, li in enumerate(extras)
                ],
            )
            receipts.append(delta.receipt)
            ids = tuple(li.line_id for li in members)
            first = members[0]
            findings.append(
                Finding(
                    finding_id=_finding_id("duplicate", *ids),
                    type="duplicate_charge",
                    severity="error",
                    title=f"Charge {first.description!r} billed {len(members)}×",
                    explanation=(
                        f"{first.description!r} at {first.amount.value} appears on lines "
                        f"{', '.join(ids)}. {len(extras)} appear to be duplicates."
                    ),
                    line_ids=ids,
                    claimed_value=first.amount.value,
                    claimed_span_id=first.amount.span.span_id,
                    delta_receipt_id=delta.receipt_id,
                )
            )
        return CheckOutput(tuple(findings), tuple(receipts))
