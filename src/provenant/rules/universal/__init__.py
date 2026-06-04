"""The universal rule pack: arithmetic integrity for any itemized bill.

These rules are not domain law; they are the arithmetic a bill asserts about
itself. They apply to a hospital bill, a phone bill, a hotel folio, or a
freelance invoice equally, which is why this pack is always active.
"""

from __future__ import annotations

from provenant.rules.base import Check, Rule, RulePack
from provenant.rules.universal.checks import (
    DuplicateChargeCheck,
    LineMathCheck,
    TotalReconcileCheck,
)

__all__ = ["UniversalPack", "load"]

_VERSION = "2026.06.0"
_SOURCE = "Provenant Universal Pack (arithmetic integrity)"

_RULES: tuple[Rule, ...] = (
    Rule(
        rule_id="universal.line_math",
        pack="universal",
        pack_version=_VERSION,
        title="Line extension must equal quantity times unit price",
        source=_SOURCE,
        text=(
            "For every line item, the printed amount must equal quantity multiplied "
            "by unit price. A mismatch beyond rounding tolerance is a billing error."
        ),
        keywords=("line item", "extension", "quantity", "unit price", "amount", "arithmetic"),
    ),
    Rule(
        rule_id="universal.total_reconcile",
        pack="universal",
        pack_version=_VERSION,
        title="Document total must equal the sum of its lines",
        source=_SOURCE,
        text=(
            "The invoice total must reconcile to the sum of the individual line "
            "amounts. A total that exceeds the recomputed sum overstates what is owed."
        ),
        keywords=("total", "subtotal", "sum", "reconciliation", "grand total"),
    ),
    Rule(
        rule_id="universal.duplicate",
        pack="universal",
        pack_version=_VERSION,
        title="A charge must not be billed more than once",
        source=_SOURCE,
        text=(
            "An identical service, code, and amount appearing on multiple lines is a "
            "probable duplicate charge; only one instance is legitimately owed unless "
            "the quantity justifies repetition."
        ),
        keywords=("duplicate", "double charge", "repeated", "twice", "redundant"),
    ),
)


class UniversalPack:
    name = "universal"
    version = _VERSION

    def rules(self) -> tuple[Rule, ...]:
        return _RULES

    def checks(self) -> tuple[Check, ...]:
        return (LineMathCheck(), TotalReconcileCheck(), DuplicateChargeCheck())


def load() -> RulePack:
    return UniversalPack()
