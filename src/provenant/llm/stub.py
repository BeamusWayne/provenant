"""Deterministic offline LLM — the default provider.

Like trace-vault's replay philosophy: the whole agent runs, end to end, with no
API key and byte-identical output, so CI and the public demo are reproducible and
free. The provider routes on a ``TASK:`` marker placed on the first line of the
system prompt by the agent operations (:mod:`provenant.llm.ops`) and returns a
fixed, sensible piece of *language* for that task. It never emits a number — the
numbers in any letter are spliced in by code from receipts, not by this stub.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from provenant.llm.base import Message, RawCompletion

__all__ = ["ReplayProvider"]

_TASK_RE = re.compile(r"^TASK:\s*([a-z_]+)", re.IGNORECASE)

_CANNED: dict[str, str] = {
    "draft_cover": (
        "I am writing to formally dispute several charges on the enclosed statement. "
        "An itemized review identified specific discrepancies, detailed below, each "
        "accompanied by the exact figure it concerns. I request that these be "
        "corrected and a revised statement issued."
    ),
    "draft_closing": (
        "Please review the itemized discrepancies above and issue a corrected "
        "statement. I am happy to provide any further documentation needed."
    ),
    "plan": (
        "Plan: identify the document type, recompute each line against quantity and "
        "unit price, reconcile the total, screen for duplicate charges, and apply the "
        "active rule packs before verifying every figure against its receipt."
    ),
    "clarify": (
        "One value could not be read with confidence. Please confirm the correct "
        "amount so the audit can proceed without guessing."
    ),
}


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class ReplayProvider:
    """A fixed-output provider. ``model`` is reported as ``replay``."""

    model = "replay"

    def generate(
        self,
        messages: Sequence[Message],
        *,
        max_tokens: int,
        temperature: float,
    ) -> RawCompletion:
        task = self._task(messages)
        text = _CANNED.get(task, "Acknowledged.")
        prompt_tokens = sum(_estimate_tokens(m.content) for m in messages)
        return RawCompletion(
            text=text,
            prompt_tokens=prompt_tokens,
            completion_tokens=_estimate_tokens(text),
            cost_usd=None,  # gateway estimates from the pricing table
        )

    @staticmethod
    def _task(messages: Sequence[Message]) -> str:
        for message in messages:
            if message.role == "system":
                match = _TASK_RE.match(message.content.strip())
                if match:
                    return match.group(1).lower()
        return ""
