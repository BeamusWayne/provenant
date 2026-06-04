"""The compute engine: every number born with a receipt, no provenance gaps."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.compute import ComputeEngine, ComputeError, Operand


def test_line_total_produces_receipt_with_provenance(engine: ComputeEngine) -> None:
    result = engine.compute(
        "line_total",
        [
            Operand("qty", "3", source_span_id="line:14:qty"),
            Operand("unit_price", "12.50", source_span_id="line:14:unit_price"),
        ],
    )
    assert result.value == Decimal("37.50")
    assert engine.signer.verify(result.receipt)
    spans = {i.source_span_id for i in result.receipt.inputs}
    assert spans == {"line:14:qty", "line:14:unit_price"}


def test_sum_is_variadic(engine: ComputeEngine) -> None:
    result = engine.compute(
        "sum",
        [
            Operand("a", "10.00", source_span_id="line:1:amount"),
            Operand("b", "20.00", source_span_id="line:2:amount"),
            Operand("c", "30.00", source_span_id="line:3:amount"),
        ],
    )
    assert result.value == Decimal("60.00")


def test_unknown_formula_raises(engine: ComputeEngine) -> None:
    with pytest.raises(ComputeError, match="unknown formula_id"):
        engine.compute("definitely_not_a_formula", [])


def test_source_operand_without_span_is_refused(engine: ComputeEngine) -> None:
    with pytest.raises(ComputeError, match="no source_span_id"):
        engine.compute(
            "line_total",
            [Operand("qty", "1"), Operand("unit_price", "2", source_span_id="line:1:up")],
        )


def test_derived_operand_without_receipt_is_refused(engine: ComputeEngine) -> None:
    with pytest.raises(ComputeError, match="no derived_from_receipt_id"):
        engine.compute(
            "sum",
            [Operand("a", "1", origin="derived")],
        )


def test_derived_chain_reconciles_a_total(engine: ComputeEngine) -> None:
    """Compute two line totals, then a grand total from the derived line totals.

    This is the real reconciliation shape: the total's operands are *derived*,
    each pointing at the receipt that produced it — full end-to-end provenance.
    """
    line1 = engine.compute(
        "line_total",
        [
            Operand("qty", "2", source_span_id="line:1:qty"),
            Operand("unit_price", "5.00", source_span_id="line:1:unit_price"),
        ],
    )
    line2 = engine.compute(
        "line_total",
        [
            Operand("qty", "1", source_span_id="line:2:qty"),
            Operand("unit_price", "8.25", source_span_id="line:2:unit_price"),
        ],
    )
    total = engine.compute(
        "sum",
        [
            Operand("l1", line1.value, origin="derived", derived_from_receipt_id=line1.receipt_id),
            Operand("l2", line2.value, origin="derived", derived_from_receipt_id=line2.receipt_id),
        ],
    )
    assert total.value == Decimal("18.25")
    derived = {i.derived_from_receipt_id for i in total.receipt.inputs}
    assert derived == {line1.receipt_id, line2.receipt_id}


def test_constant_operand_needs_no_span(engine: ComputeEngine) -> None:
    # A tax rate is a constant; it carries no document span and that is allowed.
    result = engine.compute(
        "percent_of",
        [
            Operand("base", "100.00", source_span_id="line:9:amount"),
            Operand("rate", "0.0825", origin="constant"),
        ],
    )
    assert result.value == Decimal("8.250000")
