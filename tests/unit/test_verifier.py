"""The independent Verifier — including the tampered-book integrity short-circuit."""

from __future__ import annotations

from decimal import Decimal

from provenant.core.compute import ComputeEngine, Operand
from provenant.domain.findings import Finding, FindingsReport
from provenant.verify.verifier import Verdict, verify_report


def _finding(receipt_id: str, ftype: str = "line_math_error") -> Finding:
    return Finding(
        finding_id="f1",
        type=ftype,
        severity="error",
        title="t",
        explanation="",
        delta_receipt_id=receipt_id,
    )


def test_supported_when_book_intact(engine: ComputeEngine) -> None:
    delta = engine.compute("sum", [Operand("a", "10.00", source_span_id="line:1:amount")])
    book = engine.fresh_book().add(delta.receipt)
    report = FindingsReport(case_id="c", findings=(_finding(delta.receipt_id),))
    result = verify_report(report, book)
    assert result.book_intact is True
    assert result.verdicts[0].verdict == Verdict.SUPPORTED


def test_unbundling_is_needs_human(engine: ComputeEngine) -> None:
    delta = engine.compute("sum", [Operand("a", "95.00", source_span_id="line:6:amount")])
    book = engine.fresh_book().add(delta.receipt)
    report = FindingsReport(
        case_id="c", findings=(_finding(delta.receipt_id, "unbundling_violation"),)
    )
    result = verify_report(report, book)
    assert result.verdicts[0].verdict == Verdict.NEEDS_HUMAN


def test_tampered_book_quarantines_every_finding(engine: ComputeEngine) -> None:
    # A valid per-finding delta receipt, plus an UNRELATED receipt that we tamper.
    delta = engine.compute("sum", [Operand("a", "10.00", source_span_id="line:1:amount")])
    other = engine.compute("sum", [Operand("b", "5.00", source_span_id="line:2:amount")])
    forged = other.receipt.model_copy(update={"output": Decimal("9999.00")})
    book = engine.fresh_book().add(delta.receipt).add(forged)
    report = FindingsReport(case_id="c", findings=(_finding(delta.receipt_id),))

    result = verify_report(report, book)
    assert result.book_intact is False
    assert len(result.supported) == 0
    assert result.verdicts[0].verdict == Verdict.QUARANTINED
    assert "integrity" in result.verdicts[0].reason
