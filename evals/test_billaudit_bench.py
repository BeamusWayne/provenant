"""BillAudit-Bench as a CI gate.

The objective delta-assertion scorer (no LLM judge) must report perfect recall,
perfect precision, exact totals, and full receipt faithfulness across the labeled
synthetic suite. A regression in any check, the engine, or the reconciliation
fails the merge.
"""

from __future__ import annotations

import pytest

from evals.scorer import CaseScore, run_bench

pytestmark = pytest.mark.eval

_REPORT = run_bench()


def test_recall_is_perfect() -> None:
    assert _REPORT.recall == 1.0, f"missed injected errors (recall={_REPORT.recall})"


def test_precision_is_perfect() -> None:
    assert _REPORT.precision == 1.0, f"false positives present (precision={_REPORT.precision})"


def test_all_totals_exact() -> None:
    assert _REPORT.exact_total_rate == 1.0


def test_receipt_faithfulness_is_perfect() -> None:
    assert _REPORT.faithfulness == 1.0


@pytest.mark.parametrize("case", _REPORT.cases, ids=lambda c: c.name)
def test_case_passes(case: CaseScore) -> None:
    assert case.ok, (
        f"{case.name}: detected {case.detected}/{case.injected}, "
        f"fp={case.false_positives}, total_exact={case.total_exact}, "
        f"book_intact={case.book_intact}"
    )
