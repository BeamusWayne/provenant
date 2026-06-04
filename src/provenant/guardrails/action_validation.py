"""Post-LLM action validation (OWASP LLM06 — excessive agency).

The only outbound action Provenant takes is producing a dispute letter for the
user to send. This rail enforces, at the dispatch boundary, that:

* the user explicitly **approved** (no autonomous send — the agent has no send
  credentials and the graph pauses for consent), and
* the channel is **export-only** (v1 never transmits on the user's behalf), and
* the letter actually **cites proven receipts** (nothing is "disputed" on vibes).

A violation blocks the dispatch rather than trusting the model to have behaved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from provenant.guardrails.base import GuardrailHit, GuardrailVerdict, Owasp

if TYPE_CHECKING:
    from provenant.llm.ops import DisputeLetter

__all__ = ["validate_dispatch"]

# Channels Provenant knows about. v1 permits only "export"; the others are named
# so the guard below is meaningful (and reachable) rather than vacuous.
DispatchMode = Literal["export", "email", "fax"]
_ALLOWED_MODES = frozenset({"export"})


def validate_dispatch(
    letter: DisputeLetter,
    *,
    approved: bool,
    mode: DispatchMode = "export",
) -> GuardrailVerdict:
    hits: list[GuardrailHit] = []
    if not approved:
        hits.append(
            GuardrailHit(
                rule="requires_human_approval",
                owasp=Owasp.EXCESSIVE_AGENCY,
                detail="dispatch attempted without an explicit human approval token",
            )
        )
    if mode not in _ALLOWED_MODES:
        hits.append(
            GuardrailHit(
                rule="export_only",
                owasp=Owasp.EXCESSIVE_AGENCY,
                detail=f"channel {mode!r} is not permitted; v1 is export-only (no auto-send)",
            )
        )
    if hits:
        return GuardrailVerdict("action_validation", action="block", hits=tuple(hits))
    if not letter.cited_receipt_ids:
        return GuardrailVerdict(
            "action_validation",
            action="flag",
            hits=(
                GuardrailHit(
                    rule="no_proven_findings",
                    owasp=Owasp.IMPROPER_OUTPUT,
                    detail="letter cites no verified receipts; nothing to dispute",
                ),
            ),
        )
    return GuardrailVerdict("action_validation", action="allow")
