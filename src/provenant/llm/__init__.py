"""Model-agnostic LLM layer: gateway, budget, deterministic replay, agent ops."""

from __future__ import annotations

from provenant.llm.base import Completion, LLMClient, LLMError, Message, Usage
from provenant.llm.budget import BudgetExceededError, SessionBudget
from provenant.llm.gateway import LLMGateway, budget_from_settings, build_gateway
from provenant.llm.ops import DisputeLetter, clarify_question, draft_dispute_letter
from provenant.llm.stub import ReplayProvider

__all__ = [
    "BudgetExceededError",
    "Completion",
    "DisputeLetter",
    "LLMClient",
    "LLMError",
    "LLMGateway",
    "Message",
    "ReplayProvider",
    "SessionBudget",
    "Usage",
    "budget_from_settings",
    "build_gateway",
    "clarify_question",
    "draft_dispute_letter",
]
