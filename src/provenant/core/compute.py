"""The deterministic compute engine — the only thing in Provenant that may
produce a number, and never without a receipt.

The agent (or any caller) hands the engine an :class:`Operand` for each input —
either a *source* value lifted verbatim from a document cell (with its span), a
named *constant* (e.g. a tax rate, itself span-cited to the rule pack), or a
*derived* value that is the output of an earlier receipt. The engine:

1. resolves operands to exact Decimals,
2. applies the selected whitelisted :class:`~provenant.core.formulas.Formula`,
3. issues a signed :class:`~provenant.core.receipts.ProofReceipt` binding the
   inputs, their provenance, and the output.

The LLM is structurally unable to assert an arithmetic result: it can only ask
the engine to compute one, and what it gets back is a receipt, not a bare number.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, DivisionByZero, InvalidOperation, Overflow
from typing import TYPE_CHECKING

from provenant.core.formulas import FormulaError, get_formula
from provenant.core.money import D
from provenant.core.receipts import (
    InputOrigin,
    ProofReceipt,
    ReceiptBook,
    ReceiptInput,
    ReceiptSigner,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["ComputeEngine", "ComputeError", "ComputeResult", "Operand"]


class ComputeError(ValueError):
    """Raised when a computation cannot be carried out deterministically."""


@dataclass(frozen=True, slots=True)
class Operand:
    """One named input to a formula, carrying its provenance."""

    name: str
    value: str | int | Decimal
    origin: InputOrigin = "source"
    source_span_id: str | None = None
    derived_from_receipt_id: str | None = None

    def to_receipt_input(self) -> ReceiptInput:
        return ReceiptInput(
            name=self.name,
            value=D(self.value),
            origin=self.origin,
            source_span_id=self.source_span_id,
            derived_from_receipt_id=self.derived_from_receipt_id,
        )


@dataclass(frozen=True, slots=True)
class ComputeResult:
    """The output of a computation: the value *and* its receipt, inseparable."""

    receipt: ProofReceipt

    @property
    def value(self) -> Decimal:
        return self.receipt.output

    @property
    def receipt_id(self) -> str:
        return self.receipt.receipt_id


class ComputeEngine:
    """Stateless arithmetic oracle. Inject a signer; reuse across a case."""

    def __init__(self, signer: ReceiptSigner | None = None) -> None:
        self.signer = signer or ReceiptSigner()

    def compute(
        self,
        formula_id: str,
        operands: Sequence[Operand],
        *,
        unit: str = "USD",
    ) -> ComputeResult:
        """Apply ``formula_id`` to ``operands`` and return a signed result.

        Raises :class:`ComputeError` on unknown formula, bad operands, or any
        arithmetic fault (division by zero, overflow) — faults are surfaced, never
        papered over with a guessed number.
        """
        formula = self._resolve(formula_id)
        self._validate_provenance(operands)
        receipt_inputs = tuple(op.to_receipt_input() for op in operands)
        operand_map = {ri.name: ri.value for ri in receipt_inputs}
        try:
            output = formula.apply(operand_map)
        except FormulaError as exc:
            raise ComputeError(str(exc)) from exc
        except (InvalidOperation, DivisionByZero, Overflow) as exc:
            raise ComputeError(f"arithmetic fault in {formula_id}: {exc}") from exc
        return ComputeResult(
            receipt=self.signer.issue(
                formula_id=formula.id,
                formula_expr=formula.expr,
                inputs=receipt_inputs,
                output=output,
                unit=unit,
            )
        )

    def fresh_book(self) -> ReceiptBook:
        """A new, empty receipt book bound to this engine's signer."""
        return ReceiptBook(self.signer)

    @staticmethod
    def _resolve(formula_id: str):  # type: ignore[no-untyped-def]
        try:
            return get_formula(formula_id)
        except FormulaError as exc:
            raise ComputeError(str(exc)) from exc

    @staticmethod
    def _validate_provenance(operands: Sequence[Operand]) -> None:
        """Every operand must carry provenance appropriate to its origin.

        A 'source' operand without a span, or a 'derived' operand without an
        upstream receipt id, is a provenance gap — refused here so it can never
        reach a receipt and masquerade as grounded.
        """
        for op in operands:
            if op.origin == "source" and not op.source_span_id:
                raise ComputeError(f"source operand {op.name!r} has no source_span_id")
            if op.origin == "derived" and not op.derived_from_receipt_id:
                raise ComputeError(
                    f"derived operand {op.name!r} has no derived_from_receipt_id"
                )
