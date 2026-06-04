"""The display contract — the serialization boundary the whole product rests on.

A figure may reach the user in exactly one of two shapes:

* :class:`VerifiedFigure` — backed by a receipt that verifies under our signer,
  whose output equals the figure. It carries the ``receipt_id`` so the UI can
  open the Proof Receipt card.
* :class:`QuarantinedFigure` — everything else. A number with no receipt, a
  number whose receipt fails verification, or a number that disagrees with its
  receipt's output is **quarantined**: shown as a grey "cannot verify" chip, with
  a reason, *never as a confident fact*.

There is no third shape and no ``raw Decimal`` shape. Code that wants to show a
number must route it through :func:`present`, so "the agent can't bluff a number
past the boundary" is enforced by the type system, not by good intentions.

The honest-scope caveat (see ADR-0003): a verified figure proves the *arithmetic*
was performed faithfully over the *bound inputs*. It does **not** prove the inputs
were extracted correctly or that the right formula/rule was chosen — those are
guarded separately (extraction confidence + clarify gate; cited, versioned rule
packs). The contract guarantees fidelity and provenance, not domain omniscience.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

from provenant.core.money import D, quantize_money

if TYPE_CHECKING:
    from provenant.core.receipts import ReceiptBook

__all__ = [
    "Figure",
    "PresentedFigure",
    "QuarantinedFigure",
    "VerifiedFigure",
    "present",
    "present_claim",
]


class VerifiedFigure(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["verified"] = "verified"
    value: Decimal
    display: str
    unit: str
    receipt_id: str
    formula_id: str


class QuarantinedFigure(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Literal["quarantined"] = "quarantined"
    claimed_value: Decimal | None = None
    reason: str


PresentedFigure = VerifiedFigure | QuarantinedFigure
Figure = PresentedFigure  # public alias


def present(receipt_id: str, book: ReceiptBook, *, unit: str = "USD") -> PresentedFigure:
    """Present the value of ``receipt_id`` from ``book``, or quarantine it.

    This is the *safe* path: there is no caller-supplied number to disagree with,
    because the value is read straight from the verified receipt.
    """
    receipt = book.get(receipt_id)
    if receipt is None:
        return QuarantinedFigure(reason=f"no receipt with id {receipt_id!r}")
    if not book.is_valid(receipt_id):
        return QuarantinedFigure(
            claimed_value=receipt.output,
            reason=f"receipt {receipt_id!r} failed signature verification",
        )
    return VerifiedFigure(
        value=receipt.output,
        display=_format(receipt.output, receipt.unit),
        unit=receipt.unit,
        receipt_id=receipt.receipt_id,
        formula_id=receipt.formula_id,
    )


def present_claim(
    claimed_value: str | int | Decimal,
    receipt_id: str | None,
    book: ReceiptBook,
    *,
    unit: str = "USD",
) -> PresentedFigure:
    """Present a number the caller *claims*, only if a receipt backs that exact value.

    The strict, adversarial path: a value is asserted and points at a receipt; we
    render it verified only if the receipt exists, verifies, and its output matches
    the claim. Any mismatch is quarantined — precisely the "number someone wanted to
    assert without backing" case. Findings in this codebase carry receipt ids (not
    independent claims), so the Verifier resolves them via :func:`present`; this
    primitive is exercised by the test suite to prove the property and is the
    conceptual basis of the dispatch letter's receipt-backed-figure guard
    (:func:`provenant.guardrails.action_validation.stray_figures`).
    """
    claim = D(claimed_value)
    if receipt_id is None:
        return QuarantinedFigure(claimed_value=claim, reason="no receipt cited for claim")
    receipt = book.get(receipt_id)
    if receipt is None:
        return QuarantinedFigure(
            claimed_value=claim, reason=f"cited receipt {receipt_id!r} not found"
        )
    if not book.is_valid(receipt_id):
        return QuarantinedFigure(
            claimed_value=claim,
            reason=f"cited receipt {receipt_id!r} failed signature verification",
        )
    if receipt.output != claim:
        return QuarantinedFigure(
            claimed_value=claim,
            reason=(
                f"claimed {claim} but receipt {receipt_id!r} computes {receipt.output}"
            ),
        )
    return VerifiedFigure(
        value=receipt.output,
        display=_format(receipt.output, receipt.unit),
        unit=receipt.unit,
        receipt_id=receipt.receipt_id,
        formula_id=receipt.formula_id,
    )


def _format(value: Decimal, unit: str) -> str:
    if unit == "USD":
        return f"${quantize_money(value)}"
    if unit == "percent":
        return f"{value}%"
    if unit == "count":
        return f"{value.normalize():f}"
    return f"{value} {unit}"
