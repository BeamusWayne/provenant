"""Defense-in-depth guardrails, each mapped to an OWASP LLM Top-10 id.

Pre-LLM rails (:func:`pre_llm_scan`) screen untrusted uploads for injection and
scrub PII before any model call. The post-LLM rail
(:func:`provenant.guardrails.action_validation.validate_dispatch`) fences the only
outbound action behind explicit human approval.
"""

from __future__ import annotations

from dataclasses import dataclass

from provenant.guardrails.action_validation import validate_dispatch
from provenant.guardrails.base import GuardrailHit, GuardrailVerdict, Owasp
from provenant.guardrails.injection import scan_injection
from provenant.guardrails.pii import scrub_pii

__all__ = [
    "GuardrailHit",
    "GuardrailVerdict",
    "Owasp",
    "PreLlmScan",
    "pre_llm_scan",
    "scan_injection",
    "scrub_pii",
    "validate_dispatch",
]


@dataclass(frozen=True, slots=True)
class PreLlmScan:
    scrubbed_text: str
    injection: GuardrailVerdict
    pii: GuardrailVerdict

    @property
    def blocked(self) -> bool:
        return self.injection.blocked

    def verdicts(self) -> tuple[GuardrailVerdict, ...]:
        return (self.injection, self.pii)


def pre_llm_scan(text: str) -> PreLlmScan:
    """Run the pre-LLM rails over untrusted document text."""
    injection = scan_injection(text)
    scrubbed, pii = scrub_pii(text)
    return PreLlmScan(scrubbed_text=scrubbed, injection=injection, pii=pii)
