"""The LLM gateway — one choke point for every model call.

Wrapping any :class:`Provider`, the gateway enforces the session budget *before*
dispatch, attributes a cost to the result *after*, and fires an ``on_call`` hook
so observability and the cost meter see every call uniformly. Higher layers hold
an :class:`LLMClient` and never know whether the backend is the offline replay
stub or a live model behind LiteLLM.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from decimal import Decimal

from provenant.config import Settings
from provenant.llm.base import Completion, LLMClient, LLMError, Message, Provider, Usage
from provenant.llm.budget import BudgetExceededError, SessionBudget
from provenant.llm.pricing import estimate_cost
from provenant.llm.stub import ReplayProvider

__all__ = ["LLMGateway", "budget_from_settings", "build_gateway"]

OnCall = Callable[[Sequence[Message], Completion, SessionBudget], None]


class LLMGateway(LLMClient):
    def __init__(
        self,
        provider: Provider,
        budget: SessionBudget,
        *,
        on_call: OnCall | None = None,
    ) -> None:
        self.provider = provider
        self.model = provider.model
        self.budget = budget
        self._on_call = on_call

    def complete(
        self,
        messages: Sequence[Message],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> Completion:
        # Forward-looking budget check: estimate this call's worst-case spend
        # (prompt tokens + the full max_tokens of output) and refuse if unaffordable.
        prompt_est = sum(len(m.content) for m in messages) // 4
        worst_cost = estimate_cost(self.model, prompt_est, max_tokens)
        self.budget.check(estimated_cost=worst_cost, estimated_tokens=prompt_est + max_tokens)
        try:
            raw = self.provider.generate(
                messages, max_tokens=max_tokens, temperature=temperature
            )
        except BudgetExceededError:
            raise
        except Exception as exc:
            raise LLMError(f"{self.model} completion failed: {exc}") from exc

        cost = (
            raw.cost_usd
            if raw.cost_usd is not None
            else estimate_cost(self.model, raw.prompt_tokens, raw.completion_tokens)
        )
        self.budget.charge(raw.prompt_tokens + raw.completion_tokens, cost)
        completion = Completion(
            text=raw.text,
            model=self.model,
            usage=Usage(
                prompt_tokens=raw.prompt_tokens,
                completion_tokens=raw.completion_tokens,
                cost_usd=cost,
            ),
        )
        if self._on_call is not None:
            self._on_call(messages, completion, self.budget)
        return completion


def budget_from_settings(settings: Settings) -> SessionBudget:
    return SessionBudget(
        max_cost_usd=Decimal(str(settings.llm.session_budget_usd)),
        max_tokens=settings.llm.max_tokens_per_session,
    )


def build_gateway(
    settings: Settings,
    budget: SessionBudget,
    *,
    on_call: OnCall | None = None,
) -> LLMGateway:
    model = settings.llm.model
    if model == "replay":
        provider: Provider = ReplayProvider()
    else:
        from provenant.llm.litellm_provider import LiteLLMProvider

        provider = LiteLLMProvider(model, timeout_s=settings.llm.request_timeout_s)
    return LLMGateway(provider, budget, on_call=on_call)
