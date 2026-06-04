"""LiteLLM-backed provider — one code path to every real model.

Imported lazily by the gateway only when a non-replay model is configured, so the
core install (and the offline test suite) never needs LiteLLM. LiteLLM normalizes
Anthropic / OpenAI / Qwen / DeepSeek / Ollama and friends behind a single
``completion`` call and reports a per-call cost we forward verbatim when present.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from provenant.llm.base import LLMError, Message, RawCompletion

__all__ = ["LiteLLMProvider"]


class LiteLLMProvider:
    def __init__(self, model: str, *, timeout_s: float = 60.0) -> None:
        try:
            import litellm
        except ImportError as exc:  # pragma: no cover - exercised only without the extra
            raise LLMError(
                "litellm is not installed. Install the 'llm' extra: `uv sync --extra llm`, "
                "or set PROVENANT_LLM__MODEL=replay to run offline."
            ) from exc
        self._litellm = litellm
        self.model = model
        self._timeout_s = timeout_s

    def generate(
        self,
        messages: Sequence[Message],
        *,
        max_tokens: int,
        temperature: float,
    ) -> RawCompletion:
        response = self._litellm.completion(
            model=self.model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=self._timeout_s,
        )
        choice = response.choices[0]
        text = choice.message.content or ""
        usage = getattr(response, "usage", None)
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        cost = self._reported_cost(response)
        return RawCompletion(
            text=text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
        )

    def _reported_cost(self, response: object) -> Decimal | None:
        hidden = getattr(response, "_hidden_params", None)
        if isinstance(hidden, dict):
            raw = hidden.get("response_cost")
            if raw is not None:
                return Decimal(str(raw))
        return None
