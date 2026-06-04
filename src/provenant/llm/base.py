"""Model-agnostic LLM contract.

One small protocol, two implementations: a deterministic offline replay provider
(:mod:`provenant.llm.stub`) and a LiteLLM-backed gateway to any real model. Higher
layers depend only on :class:`LLMClient`, so swapping Anthropic for Qwen for
Ollama is a config change, never a code change.

Crucially, the LLM is only ever asked for *language* — a clarify question's
wording, the prose of a dispute letter. Numbers come from the compute engine and
arrive as receipts. Nothing here can mint a figure.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, Protocol, runtime_checkable

__all__ = [
    "Completion",
    "LLMClient",
    "LLMError",
    "Message",
    "Provider",
    "RawCompletion",
    "Role",
    "Usage",
]

Role = Literal["system", "user", "assistant"]


class LLMError(RuntimeError):
    """Raised on any failure to obtain a completion."""


@dataclass(frozen=True, slots=True)
class Message:
    role: Role
    content: str


@dataclass(frozen=True, slots=True)
class Usage:
    prompt_tokens: int
    completion_tokens: int
    cost_usd: Decimal

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True, slots=True)
class Completion:
    text: str
    model: str
    usage: Usage


@dataclass(frozen=True, slots=True)
class RawCompletion:
    """A backend's raw output before budget/cost bookkeeping by the gateway."""

    text: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: Decimal | None = None  # provider-reported cost; gateway estimates if None


@runtime_checkable
class Provider(Protocol):
    """A concrete backend (replay, LiteLLM, …). Wrapped by the gateway."""

    model: str

    def generate(
        self,
        messages: Sequence[Message],
        *,
        max_tokens: int,
        temperature: float,
    ) -> RawCompletion: ...


class LLMClient:
    """Structural base for the public client (the gateway). ``model`` names the backend."""

    model: str

    def complete(
        self,
        messages: Sequence[Message],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> Completion:
        raise NotImplementedError
