"""The display contract: no number reaches the user un-receipted.

The headline test is ``test_claim_mismatch_is_quarantined`` — the exact moment in
the demo where the agent "wants" to assert a number it cannot back, and the
boundary turns it into a grey "cannot verify" chip instead of a confident lie.
"""

from __future__ import annotations

from decimal import Decimal

from provenant.core.compute import ComputeEngine, Operand
from provenant.core.display_contract import (
    QuarantinedFigure,
    VerifiedFigure,
    present,
    present_claim,
)


def _line_total(engine: ComputeEngine):  # type: ignore[no-untyped-def]
    return engine.compute(
        "line_total",
        [
            Operand("qty", "2", source_span_id="line:1:qty"),
            Operand("unit_price", "5.00", source_span_id="line:1:unit_price"),
        ],
    )


def test_present_verified_figure(engine: ComputeEngine) -> None:
    result = _line_total(engine)
    book = engine.fresh_book().add(result.receipt)
    figure = present(result.receipt_id, book)
    assert isinstance(figure, VerifiedFigure)
    assert figure.value == Decimal("10.00")
    assert figure.display == "$10.00"
    assert figure.receipt_id == result.receipt_id


def test_present_missing_receipt_is_quarantined(engine: ComputeEngine) -> None:
    book = engine.fresh_book()
    figure = present("deadbeefdeadbeef", book)
    assert isinstance(figure, QuarantinedFigure)
    assert "no receipt" in figure.reason


def test_present_tampered_receipt_is_quarantined(engine: ComputeEngine) -> None:
    result = _line_total(engine)
    forged = result.receipt.model_copy(update={"output": Decimal("9999.00")})
    book = engine.fresh_book().add(forged)
    figure = present(forged.receipt_id, book)
    assert isinstance(figure, QuarantinedFigure)
    assert "failed signature verification" in figure.reason


def test_claim_match_is_verified(engine: ComputeEngine) -> None:
    result = _line_total(engine)
    book = engine.fresh_book().add(result.receipt)
    figure = present_claim("10.00", result.receipt_id, book)
    assert isinstance(figure, VerifiedFigure)


def test_claim_mismatch_is_quarantined(engine: ComputeEngine) -> None:
    # The agent points at a real receipt but asserts a different number.
    result = _line_total(engine)
    book = engine.fresh_book().add(result.receipt)
    figure = present_claim("12.00", result.receipt_id, book)
    assert isinstance(figure, QuarantinedFigure)
    assert figure.claimed_value == Decimal("12.00")
    assert "receipt" in figure.reason and "computes" in figure.reason


def test_claim_without_receipt_is_quarantined(engine: ComputeEngine) -> None:
    book = engine.fresh_book()
    figure = present_claim("42.00", None, book)
    assert isinstance(figure, QuarantinedFigure)
    assert "no receipt cited" in figure.reason
