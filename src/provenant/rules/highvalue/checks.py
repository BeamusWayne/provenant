"""Example check: flag unusually large single-line charges for human review.

This is the worked example from docs/tutorials/05-extending.md — a minimal, real
check showing the pack-authoring pattern: read the case file, receipt-back any
figure you surface, and emit a Finding. It is not active by default; enable it via
``PROVENANT_RULES__PACKS=universal,medical_ncci,highvalue``.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from provenant.core.compute import Operand
from provenant.domain.findings import Finding
from provenant.rules.base import AuditContext, CheckOutput

if TYPE_CHECKING:
    from provenant.core.receipts import ProofReceipt

_THRESHOLD = Decimal("1000")


class HighValueLineCheck:
    id = "highvalue.large_line"
    finding_type = "quantity_anomaly"

    def run(self, ctx: AuditContext) -> CheckOutput:
        findings: list[Finding] = []
        receipts: list[ProofReceipt] = []
        for li in ctx.casefile.line_items:
            if li.amount.value is None or li.amount.value <= _THRESHOLD:
                continue
            # Receipt-back the amount we surface, like any other figure.
            amount = ctx.engine.compute(
                "sum",
                [Operand("amount", li.amount.value, source_span_id=li.amount.span.span_id)],
            )
            receipts.append(amount.receipt)
            findings.append(
                Finding(
                    finding_id=f"highvalue-{li.line_id}",
                    type="quantity_anomaly",
                    severity="warning",
                    title=f"Line {li.line_id}: unusually large charge",
                    explanation=(
                        f"{li.description!r} is charged {li.amount.value}, above the "
                        "review threshold."
                    ),
                    line_ids=(li.line_id,),
                    claimed_value=li.amount.value,
                    claimed_span_id=li.amount.span.span_id,
                    delta_receipt_id=amount.receipt_id,
                )
            )
        return CheckOutput(tuple(findings), tuple(receipts))
