"""Guardrail vocabulary, with every rail tagged to an OWASP LLM Top-10 id.

A guardrail returns a :class:`GuardrailVerdict`: did it pass, what did it hit, and
what action the pipeline should take (``allow`` / ``flag`` / ``block``). Uploaded
documents are *untrusted input*, so these rails run before and after the model —
the README maps each to its OWASP id so the threat model is legible, not implied.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

__all__ = ["Action", "GuardrailHit", "GuardrailVerdict", "Owasp"]

Action = Literal["allow", "flag", "block"]


class Owasp(StrEnum):
    PROMPT_INJECTION = "LLM01"
    SENSITIVE_INFO = "LLM02"
    IMPROPER_OUTPUT = "LLM05"
    EXCESSIVE_AGENCY = "LLM06"
    UNBOUNDED_CONSUMPTION = "LLM10"


@dataclass(frozen=True, slots=True)
class GuardrailHit:
    rule: str
    owasp: Owasp
    detail: str
    excerpt: str | None = None


@dataclass(frozen=True, slots=True)
class GuardrailVerdict:
    name: str
    action: Action
    hits: tuple[GuardrailHit, ...] = ()

    @property
    def passed(self) -> bool:
        return self.action == "allow"

    @property
    def blocked(self) -> bool:
        return self.action == "block"

    def to_event(self) -> dict[str, object]:
        return {
            "guardrail": self.name,
            "action": self.action,
            "hits": [
                {"rule": h.rule, "owasp": str(h.owasp), "detail": h.detail, "excerpt": h.excerpt}
                for h in self.hits
            ],
        }
