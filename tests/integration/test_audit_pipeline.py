"""End-to-end deterministic pipeline: upload -> extract -> run_audit -> receipts.

These tests pin exact dollar figures so a regression in any check, the engine, or
the reconciliation surfaces immediately.
"""

from __future__ import annotations

import pytest

from provenant.core.compute import ComputeEngine
from provenant.core.display_contract import VerifiedFigure
from provenant.core.money import D
from provenant.extract.extractor import extract
from provenant.extract.synthetic import SyntheticBill, bench_suite, demo_bill
from provenant.rules.registry import load_packs
from provenant.rules.runner import run_audit

_PACKS = load_packs(["universal", "medical_ncci"])
_TOL = D("0.005")

pytestmark = pytest.mark.integration


def test_demo_bill_finds_three_receipted_overcharges(engine: ComputeEngine) -> None:
    bill = demo_bill()
    case = extract(bill.upload, case_id="case-demo")
    result = run_audit(case, engine, _PACKS, tolerance=_TOL)

    types = {f.type for f in result.report.findings}
    assert {"line_math_error", "duplicate_charge", "unbundling_violation"} <= types

    # Every receipt in the book verifies under our signer.
    assert result.book.verify_all() is True

    # The headline total overcharge is provable and equals 18 + 120 + 95.
    total = result.report.present_total(result.book)
    assert isinstance(total, VerifiedFigure)
    assert total.value == D("233.00")
    assert total.value == bill.expected_total_overcharge


def test_demo_findings_present_with_provenance(engine: ComputeEngine) -> None:
    bill = demo_bill()
    case = extract(bill.upload, case_id="case-demo")
    result = run_audit(case, engine, _PACKS, tolerance=_TOL)
    presented = result.report.present(result.book)

    unbundling = next(f for f in presented if f.type == "unbundling_violation")
    assert unbundling.citation is not None
    assert unbundling.citation.pack == "medical_ncci"
    assert isinstance(unbundling.delta, VerifiedFigure)
    assert unbundling.delta.value == D("95.00")


def test_clean_bill_has_no_overcharge(engine: ComputeEngine) -> None:
    clean = next(c for c in bench_suite() if c.name == "clean")
    case = extract(clean.upload, case_id="case-clean")
    result = run_audit(case, engine, _PACKS, tolerance=_TOL)
    assert all(f.type != "line_math_error" for f in result.report.findings)
    assert result.report.present_total(result.book) is None


def test_duplicate_detection_normalizes_decimal_formatting(engine: ComputeEngine) -> None:
    # 120 and 120.00 are the same charge billed twice despite different formatting.
    upload = {
        "doc_id": "dup",
        "doc_type": "invoice",
        "currency": "USD",
        "lines": [
            {"line_id": "1", "code": "A", "description": "Widget", "qty": "1",
             "unit_price": "120", "amount": "120"},
            {"line_id": "2", "code": "A", "description": "Widget", "qty": "1",
             "unit_price": "120.00", "amount": "120.00"},
        ],
        "total": "240.00",
    }
    case = extract(upload, case_id="dup")
    result = run_audit(case, engine, _PACKS, tolerance=_TOL)
    assert any(f.type == "duplicate_charge" for f in result.report.findings)


@pytest.mark.parametrize("case", bench_suite(), ids=lambda c: c.name)
def test_bench_case_detection_and_total(case: SyntheticBill, engine: ComputeEngine) -> None:
    extracted = extract(case.upload, case_id=f"case-{case.name}")

    if case.clarify_expected:
        # A garbled cell must surface as a clarify trigger, never a silent guess.
        assert extracted.low_confidence_cells(threshold=1.0)
        return

    result = run_audit(extracted, engine, _PACKS, tolerance=_TOL)
    total = result.report.present_total(result.book)
    headline = total.value if isinstance(total, VerifiedFigure) else D("0")
    assert headline == case.expected_total_overcharge

    found_types = {f.type for f in result.report.findings}
    for injected in case.injected:
        assert injected.type in found_types, f"{case.name}: missed {injected.type}"
    assert result.book.verify_all() is True
