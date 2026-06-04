"""LLM gateway: replay determinism, budget kill-switch, fenced drafting."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.compute import ComputeEngine, Operand
from provenant.domain.findings import Finding, FindingsReport
from provenant.llm.base import Message
from provenant.llm.budget import BudgetExceededError, SessionBudget
from provenant.llm.gateway import LLMGateway
from provenant.llm.ops import draft_dispute_letter
from provenant.llm.stub import ReplayProvider


def _gateway(budget: SessionBudget) -> LLMGateway:
    return LLMGateway(ReplayProvider(), budget)


def test_replay_is_deterministic_and_charges_budget() -> None:
    budget = SessionBudget(max_cost_usd=Decimal("0.50"), max_tokens=200_000)
    gw = _gateway(budget)
    messages = [Message("system", "TASK: draft_cover"), Message("user", "context")]
    a = gw.complete(messages)
    b = gw.complete(messages)
    assert a.text == b.text
    assert "dispute" in a.text.lower()
    assert budget.spent_usd > 0
    assert budget.calls == 2


def test_budget_kill_switch_trips_after_exhaustion() -> None:
    budget = SessionBudget(max_cost_usd=Decimal("0.0001"), max_tokens=10**9)
    gw = _gateway(budget)
    gw.complete([Message("system", "TASK: plan"), Message("user", "x")])  # spends > ceiling
    with pytest.raises(BudgetExceededError):
        gw.complete([Message("user", "again")])


def test_budget_check_refuses_when_already_exhausted() -> None:
    budget = SessionBudget(max_cost_usd=Decimal("1"), max_tokens=5)
    budget.charge(tokens=5, cost_usd=Decimal("0.10"))
    with pytest.raises(BudgetExceededError):
        budget.check()


def test_draft_includes_verified_excludes_quarantined(engine: ComputeEngine) -> None:
    delta = engine.compute("sum", [Operand("a", "10.00", source_span_id="line:1:amount")])
    book = engine.fresh_book().add(delta.receipt)
    verified = Finding(
        finding_id="ok",
        type="duplicate_charge",
        severity="error",
        title="Duplicate ECG",
        explanation="",
        delta_receipt_id=delta.receipt_id,
    )
    quarantined = Finding(
        finding_id="bad",
        type="line_math_error",
        severity="error",
        title="Unbacked claim",
        explanation="",
        delta_receipt_id="deadbeefdeadbeef",  # no such receipt -> quarantined
    )
    report = FindingsReport(case_id="case-x", findings=(verified, quarantined))

    letter = draft_dispute_letter(
        report,
        book,
        provider_name="Lakeside Regional",
        llm=_gateway(SessionBudget(max_cost_usd=Decimal("1"), max_tokens=10**9)),
    )
    assert "ok" in letter.included_finding_ids
    assert "bad" in letter.excluded_finding_ids
    assert delta.receipt_id in letter.cited_receipt_ids
    assert "$10.00" in letter.body
    assert "deadbeefdeadbeef" not in letter.body
