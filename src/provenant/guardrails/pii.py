"""PII detection and scrubbing (OWASP LLM02 — sensitive information disclosure).

Bills carry patient identifiers. Before any text is sent to a model or written
into a trace, this rail redacts the obvious direct identifiers so they do not
leak into prompts, logs, or spans. It is a regex baseline that the optional
``guardrails`` extra upgrades to Microsoft Presidio for NER-grade coverage; the
baseline keeps the core install light and the offline demo self-contained.
"""

from __future__ import annotations

import re

from provenant.guardrails.base import Action, GuardrailHit, GuardrailVerdict, Owasp

__all__ = ["scrub_pii"]

_PII: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("credit_card", re.compile(r"\b(?:\d{4}[ -]){3}\d{4}\b|\b\d{16}\b")),
    ("phone", re.compile(r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b")),
    ("mrn", re.compile(r"\bMRN[:#]?\s?\d{5,}\b", re.I)),
)


def scrub_pii(text: str) -> tuple[str, GuardrailVerdict]:
    """Return ``(scrubbed_text, verdict)``. PII is flagged, not blocked."""
    scrubbed = text
    hits: list[GuardrailHit] = []
    for label, pattern in _PII:
        found = pattern.findall(scrubbed)
        if found:
            count = len(found)
            hits.append(
                GuardrailHit(
                    rule=f"pii_{label}",
                    owasp=Owasp.SENSITIVE_INFO,
                    detail=f"redacted {count} {label} value(s)",
                )
            )
            scrubbed = pattern.sub(f"[REDACTED:{label.upper()}]", scrubbed)
    action: Action = "flag" if hits else "allow"
    return scrubbed, GuardrailVerdict(name="pii_scrub", action=action, hits=tuple(hits))
