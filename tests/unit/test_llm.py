"""LLM gateway: replay determinism, budget kill-switch, fenced drafting."""

from __future__ import annotations

from decimal import Decimal

import pytest

from provenant.core.compute import ComputeEngine, Operand
from provenant.domain.findings import Finding, FindingsReport
from provenant.guardrails import validate_dispatch
from provenant.llm.base import Message, RawCompletion
from provenant.llm.budget import BudgetExceededError, SessionBudget
from provenant.llm.gateway import LLMGateway
from provenant.llm.ops import DisputeLetter, draft_dispute_letter
from provenant.llm.stub import ReplayProvider


class _NumberProvider:
    """A misbehaving provider whose prose contains a money figure."""

    model = "fake"

    def generate(self, messages, *, max_tokens, temperature):  # type: ignore[no-untyped-def]
        return RawCompletion(
            text="Please remit $999.99 at once.", prompt_tokens=10, completion_tokens=10
        )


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


def test_budget_refuses_unaffordable_call_upfront() -> None:
    # Forward-looking: a budget that cannot afford even one call's worst case is
    # refused before any spend, not one call late.
    budget = SessionBudget(max_cost_usd=Decimal("0.0001"), max_tokens=10**9)
    gw = _gateway(budget)
    with pytest.raises(BudgetExceededError):
        gw.complete([Message("system", "TASK: plan"), Message("user", "x")])
    assert budget.calls == 0  # nothing was charged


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


def test_llm_prose_number_is_fenced(engine: ComputeEngine) -> None:
    # A model that emits a dollar figure in its prose is rejected wholesale; the
    # only numbers in the letter are the code-spliced, receipt-backed ones.
    delta = engine.compute("sum", [Operand("a", "10.00", source_span_id="line:1:amount")])
    book = engine.fresh_book().add(delta.receipt)
    finding = Finding(
        finding_id="ok",
        type="duplicate_charge",
        severity="error",
        title="Dup",
        explanation="",
        delta_receipt_id=delta.receipt_id,
    )
    report = FindingsReport(case_id="c", findings=(finding,))
    gw = LLMGateway(_NumberProvider(), SessionBudget(max_cost_usd=Decimal("1"), max_tokens=10**9))
    letter = draft_dispute_letter(report, book, provider_name="X", llm=gw)
    assert "$999.99" not in letter.body  # the model's number was rejected
    assert letter.prose_was_fenced is True
    assert "$10.00" in letter.body  # the receipt-backed figure remains


def test_dispatch_blocks_letter_with_unbacked_figure() -> None:
    letter = DisputeLetter(
        subject="s",
        body="Total amount disputed: $10.00. Also please pay $999.99.",
        cited_receipt_ids=("r1",),
        disputed_total_display="$10.00",
        included_finding_ids=("ok",),
        excluded_finding_ids=(),
        verified_figures=("$10.00",),
    )
    verdict = validate_dispatch(letter, approved=True)
    assert verdict.blocked  # $999.99 is not receipt-backed


def test_dispatch_blocks_non_export_channel() -> None:
    letter = DisputeLetter(
        subject="s",
        body="Total amount disputed: $10.00.",
        cited_receipt_ids=("r1",),
        disputed_total_display="$10.00",
        included_finding_ids=("ok",),
        excluded_finding_ids=(),
        verified_figures=("$10.00",),
    )
    assert validate_dispatch(letter, approved=True, mode="email").blocked
