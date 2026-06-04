"""The NCCI unbundling check.

When two line items carry codes that form an NCCI Column1/Column2 pair, the
Column 2 (component) line is the overcharge: it is already included in the
Column 1 (comprehensive) service. The component line's amount becomes the delta,
receipt-backed and cited to the specific edit.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from provenant.core.compute import Operand
from provenant.domain.findings import Finding, RuleCitation
from provenant.rules.base import AuditContext, CheckOutput
from provenant.rules.medical_ncci.edits import NCCI_EDITS, NCCI_VERSION, NcciEdit

if TYPE_CHECKING:
    from provenant.core.receipts import ProofReceipt
    from provenant.domain.casefile import LineItem


class NcciUnbundlingCheck:
    id = "medical_ncci.unbundling"
    finding_type = "unbundling_violation"

    def run(self, ctx: AuditContext) -> CheckOutput:
        by_code: dict[str, LineItem] = {
            li.code: li
            for li in ctx.casefile.line_items
            if li.code is not None and li.amount.value is not None
        }
        findings: list[Finding] = []
        receipts: list[ProofReceipt] = []
        for edit in NCCI_EDITS:
            comprehensive = by_code.get(edit.column1)
            component = by_code.get(edit.column2)
            if comprehensive is None or component is None:
                continue
            assert component.amount.value is not None
            delta = ctx.engine.compute(
                "sum",
                [
                    Operand(
                        "component_amount",
                        component.amount.value,
                        source_span_id=component.amount.span.span_id,
                    )
                ],
            )
            receipts.append(delta.receipt)
            findings.append(self._finding(edit, comprehensive, component, delta.receipt_id))
        return CheckOutput(tuple(findings), tuple(receipts))

    @staticmethod
    def _finding(
        edit: NcciEdit, comprehensive: LineItem, component: LineItem, delta_receipt_id: str
    ) -> Finding:
        modifier_note = (
            " A modifier may permit separate payment if the service was truly distinct; "
            "review with your provider."
            if edit.modifier_allowed
            else ""
        )
        return Finding(
            finding_id=f"unbundling-{component.line_id}",
            type="unbundling_violation",
            severity="error",
            title=(
                f"Possible unbundling: {edit.column2} ({edit.column2_label}) billed "
                f"alongside {edit.column1}"
            ),
            explanation=(
                f"{edit.rationale} Line {component.line_id} charges "
                f"{component.amount.value} for {edit.column2_label}, which appears "
                f"included in {edit.column1_label} (line {comprehensive.line_id})."
                f"{modifier_note}"
            ),
            line_ids=(comprehensive.line_id, component.line_id),
            claimed_value=component.amount.value,
            claimed_span_id=component.amount.span.span_id,
            delta_receipt_id=delta_receipt_id,
            citation=RuleCitation(
                rule_id=edit.edit_id,
                pack="medical_ncci",
                pack_version=NCCI_VERSION,
                title=f"NCCI PTP edit {edit.column1}/{edit.column2}",
                source="CMS NCCI PTP edits (illustrative subset — not the licensed table)",
            ),
        )
