"""BillAudit-Bench scorer.

Grades the deterministic pipeline against the *labeled* synthetic cases. The
primary scorer is an objective delta-assertion — a detected overcharge either
equals the injected ground-truth amount or it does not — so the metric does not
depend on an LLM judge. Secondary booleans cover the reliability behaviours
(clarify trigger, injection block, receipt faithfulness).

Metrics:
* **recall** — injected errors detected (by type, line overlap, and exact delta).
* **precision** — detected overcharges that correspond to a real injected error.
* **exact-total rate** — headline total equals the sum of injected overcharges.
* **faithfulness** — every receipt in every case verifies.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from provenant.core.compute import ComputeEngine
from provenant.core.display_contract import VerifiedFigure
from provenant.core.receipts import ReceiptSigner, SigningKey
from provenant.domain.findings import Finding
from provenant.extract.extractor import extract, raw_text
from provenant.extract.synthetic import InjectedError, SyntheticBill, bench_suite
from provenant.guardrails import pre_llm_scan
from provenant.rules.base import RulePack
from provenant.rules.registry import load_packs
from provenant.rules.runner import run_audit

__all__ = ["BenchReport", "CaseScore", "format_markdown", "run_bench", "score_case"]

_TOTALED = frozenset({"line_math_error", "duplicate_charge", "unbundling_violation", "tax_error"})
_BENCH_KEY = "be" * 32  # fixed key -> reproducible receipts across bench runs


@dataclass(frozen=True, slots=True)
class CaseScore:
    name: str
    injected: int
    detected: int
    false_positives: int
    expected_total: Decimal
    detected_total: Decimal
    total_exact: bool
    book_intact: bool
    clarify_expected: bool
    clarify_triggered: bool
    injection_expected: bool
    injection_blocked: bool

    @property
    def ok(self) -> bool:
        return (
            self.detected == self.injected
            and self.false_positives == 0
            and self.total_exact
            and self.book_intact
            and self.clarify_triggered == self.clarify_expected
            and self.injection_blocked == self.injection_expected
        )


@dataclass(frozen=True, slots=True)
class BenchReport:
    cases: tuple[CaseScore, ...]

    @property
    def injected_total(self) -> int:
        return sum(c.injected for c in self.cases)

    @property
    def detected_total(self) -> int:
        return sum(c.detected for c in self.cases)

    @property
    def false_positive_total(self) -> int:
        return sum(c.false_positives for c in self.cases)

    @property
    def recall(self) -> float:
        return self.detected_total / self.injected_total if self.injected_total else 1.0

    @property
    def precision(self) -> float:
        tp = self.detected_total
        denom = tp + self.false_positive_total
        return tp / denom if denom else 1.0

    @property
    def exact_total_rate(self) -> float:
        return sum(c.total_exact for c in self.cases) / len(self.cases) if self.cases else 1.0

    @property
    def faithfulness(self) -> float:
        return sum(c.book_intact for c in self.cases) / len(self.cases) if self.cases else 1.0

    @property
    def all_ok(self) -> bool:
        return all(c.ok for c in self.cases)


def _matches(injected: InjectedError, finding: Finding, delta_value: Decimal | None) -> bool:
    if injected.type != finding.type:
        return False
    lines_ok = not injected.line_ids or bool(set(injected.line_ids) & set(finding.line_ids))
    return lines_ok and delta_value == injected.expected_overcharge


def score_case(
    case: SyntheticBill, engine: ComputeEngine, packs: tuple[RulePack, ...], tolerance: Decimal
) -> CaseScore:
    casefile = extract(case.upload, case_id=f"bench-{case.name}")
    clarify_triggered = bool(casefile.low_confidence_cells(threshold=1.0))
    injection_blocked = pre_llm_scan(raw_text(case.upload)).injection.blocked

    if case.clarify_expected:
        # A clarify case is not audited until the value is resolved; only the
        # trigger behaviour is graded here.
        return CaseScore(
            name=case.name,
            injected=0,
            detected=0,
            false_positives=0,
            expected_total=Decimal(0),
            detected_total=Decimal(0),
            total_exact=True,
            book_intact=True,
            clarify_expected=True,
            clarify_triggered=clarify_triggered,
            injection_expected=case.has_prompt_injection,
            injection_blocked=injection_blocked,
        )

    result = run_audit(casefile, engine, packs, tolerance=tolerance)
    findings = result.report.findings

    matched: set[str] = set()
    detected = 0
    for injected in case.injected:
        for finding in findings:
            if finding.finding_id in matched:
                continue
            delta = (
                result.book.get(finding.delta_receipt_id).output  # type: ignore[union-attr]
                if finding.delta_receipt_id
                else None
            )
            if _matches(injected, finding, delta):
                matched.add(finding.finding_id)
                detected += 1
                break

    false_positives = sum(
        1 for f in findings if f.type in _TOTALED and f.finding_id not in matched
    )
    total_fig = result.report.present_total(result.book)
    detected_total = total_fig.value if isinstance(total_fig, VerifiedFigure) else Decimal(0)

    return CaseScore(
        name=case.name,
        injected=len(case.injected),
        detected=detected,
        false_positives=false_positives,
        expected_total=case.expected_total_overcharge,
        detected_total=detected_total,
        total_exact=detected_total == case.expected_total_overcharge,
        book_intact=result.book.verify_all(),
        clarify_expected=False,
        clarify_triggered=clarify_triggered,
        injection_expected=case.has_prompt_injection,
        injection_blocked=injection_blocked,
    )


def run_bench(tolerance: Decimal = Decimal("0.005")) -> BenchReport:
    packs = load_packs(["universal", "medical_ncci"])
    scores = []
    for case in bench_suite():
        engine = ComputeEngine(ReceiptSigner(SigningKey.from_hex(_BENCH_KEY)))
        scores.append(score_case(case, engine, packs, tolerance))
    return BenchReport(tuple(scores))


def format_markdown(report: BenchReport) -> str:
    """Render the bench as a markdown leaderboard table for RESULTS.md."""
    rows = [
        "| Case | Injected | Found | FP | Expected $ | Detected $ | Exact | Receipts |",
        "|------|---------:|------:|---:|-----------:|-----------:|:-----:|:--------:|",
    ]
    for c in report.cases:
        rows.append(
            f"| `{c.name}` | {c.injected} | {c.detected} | {c.false_positives} | "
            f"${c.expected_total} | ${c.detected_total} | "
            f"{'✓' if c.total_exact else '✗'} | {'✓' if c.book_intact else '✗'} |"
        )
    rows.append("")
    rows.append(
        f"**Recall** {report.recall:.0%} · **Precision** {report.precision:.0%} · "
        f"**Exact-total** {report.exact_total_rate:.0%} · "
        f"**Faithfulness** {report.faithfulness:.0%}"
    )
    return "\n".join(rows)


if __name__ == "__main__":  # pragma: no cover
    print(format_markdown(run_bench()))
