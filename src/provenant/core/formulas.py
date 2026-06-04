"""The formula registry — the closed, audited whitelist of arithmetic.

This is the substance of ADR-0002 (*deterministic compute only*). The agent does
**not** run LLM-authored code in a sandbox; it selects a ``formula_id`` from this
registry and binds operands to it. There is therefore no arbitrary-code surface
to escape from: the set of operations is finite, pure, total over Decimals, and
reviewable on one screen.

Every formula:

* takes a mapping of named Decimal operands,
* returns a single exact Decimal,
* has no I/O, no clock, no randomness, no global state — same inputs, same output.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

__all__ = ["REGISTRY", "Formula", "FormulaError", "get_formula", "list_formulas"]


class FormulaError(ValueError):
    """Raised for an unknown formula or malformed operands."""


@dataclass(frozen=True, slots=True)
class Formula:
    """A named pure function over Decimal operands."""

    id: str
    expr: str
    summary: str
    operands: tuple[str, ...]
    variadic: bool
    fn: Callable[[Mapping[str, Decimal]], Decimal]

    def apply(self, operands: Mapping[str, Decimal]) -> Decimal:
        self._check(operands)
        result = self.fn(operands)
        if not isinstance(result, Decimal):  # defensive; registry fns all return Decimal
            raise FormulaError(f"formula {self.id} returned non-Decimal {result!r}")
        return result

    def _check(self, operands: Mapping[str, Decimal]) -> None:
        for value in operands.values():
            if not isinstance(value, Decimal):
                raise FormulaError(f"operand {value!r} for {self.id} is not a Decimal")
        if self.variadic:
            if not operands:
                raise FormulaError(f"formula {self.id} needs at least one operand")
            return
        missing = [name for name in self.operands if name not in operands]
        if missing:
            raise FormulaError(f"formula {self.id} missing operands: {missing}")


def _line_total(o: Mapping[str, Decimal]) -> Decimal:
    return o["qty"] * o["unit_price"]


def _sum(o: Mapping[str, Decimal]) -> Decimal:
    return sum(o.values(), Decimal(0))


def _difference(o: Mapping[str, Decimal]) -> Decimal:
    return o["minuend"] - o["subtrahend"]


def _percent_of(o: Mapping[str, Decimal]) -> Decimal:
    return o["base"] * o["rate"]


def _gross_from_net_tax(o: Mapping[str, Decimal]) -> Decimal:
    return o["net"] + o["tax"]


def _allowed_minus_paid(o: Mapping[str, Decimal]) -> Decimal:
    # Patient responsibility per an EOB line: allowed amount minus what the plan paid.
    return o["allowed"] - o["plan_paid"]


_FORMULAS: tuple[Formula, ...] = (
    Formula(
        id="line_total",
        expr="qty * unit_price",
        summary="Extended amount for one line item.",
        operands=("qty", "unit_price"),
        variadic=False,
        fn=_line_total,
    ),
    Formula(
        id="sum",
        expr="sum(operands)",
        summary="Reconcile a subtotal or total from its parts.",
        operands=(),
        variadic=True,
        fn=_sum,
    ),
    Formula(
        id="difference",
        expr="minuend - subtrahend",
        summary="A delta, e.g. claimed total minus recomputed-correct total.",
        operands=("minuend", "subtrahend"),
        variadic=False,
        fn=_difference,
    ),
    Formula(
        id="percent_of",
        expr="base * rate",
        summary="Tax, interest, or coinsurance on a base amount (rate as a fraction).",
        operands=("base", "rate"),
        variadic=False,
        fn=_percent_of,
    ),
    Formula(
        id="gross_from_net_tax",
        expr="net + tax",
        summary="Gross amount from a net amount plus its tax.",
        operands=("net", "tax"),
        variadic=False,
        fn=_gross_from_net_tax,
    ),
    Formula(
        id="allowed_minus_paid",
        expr="allowed - plan_paid",
        summary="EOB patient responsibility: allowed amount minus plan payment.",
        operands=("allowed", "plan_paid"),
        variadic=False,
        fn=_allowed_minus_paid,
    ),
)

REGISTRY: Mapping[str, Formula] = {f.id: f for f in _FORMULAS}


def get_formula(formula_id: str) -> Formula:
    try:
        return REGISTRY[formula_id]
    except KeyError as exc:
        raise FormulaError(
            f"unknown formula_id {formula_id!r}; known: {sorted(REGISTRY)}"
        ) from exc


def list_formulas() -> tuple[Formula, ...]:
    return _FORMULAS
