"""Agent operations — where the LLM is actually used, and tightly fenced.

* :func:`draft_dispute_letter` assembles the deliverable. The LLM writes only the
  cover and closing *prose*; it is **never handed a dollar figure**, and its
  output is rejected wholesale (replaced with safe canned text) if it contains
  any number at all. Every figure in the body is spliced in by code from verified
  receipts; a finding whose delta is quarantined is **excluded** from the letter.
  The letter also carries ``verified_figures`` — the exact receipt-backed money
  strings that legitimately appear — so the dispatch guardrail can assert no other
  number leaked in (see :mod:`provenant.guardrails.action_validation`).
* :func:`clarify_question` is fully deterministic: a question about a number is
  templated, never phrased by a model.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict

from provenant.core.display_contract import VerifiedFigure
from provenant.core.receipts import ReceiptBook
from provenant.domain.casefile import Cell
from provenant.domain.findings import FindingsReport
from provenant.llm.base import LLMClient, Message

__all__ = ["DisputeLetter", "clarify_question", "contains_number", "draft_dispute_letter"]

# Any currency symbol, decimal, or multi-digit run. Well-formed cover/closing
# prose needs none; a model that emits one is rejected, not edited.
_NUMBER_RE = re.compile(r"[$€£¥]|\d[\d,]*\.\d|\b\d{2,}\b")

_SAFE_COVER = (
    "I am writing to formally dispute several charges on the enclosed statement. "
    "An itemized review identified specific discrepancies, each detailed below with "
    "the exact figure it concerns. I request that these be corrected and a revised "
    "statement issued."
)
_SAFE_CLOSING = (
    "Please review the itemized discrepancies above and issue a corrected statement. "
    "I am happy to provide any further documentation needed."
)


class DisputeLetter(BaseModel):
    model_config = ConfigDict(frozen=True)

    subject: str
    body: str
    cited_receipt_ids: tuple[str, ...]
    disputed_total_display: str | None
    included_finding_ids: tuple[str, ...]
    excluded_finding_ids: tuple[str, ...]
    verified_figures: tuple[str, ...] = ()
    prose_was_fenced: bool = False


def contains_number(text: str) -> bool:
    return _NUMBER_RE.search(text) is not None


def _fenced_prose(llm: LLMClient, task: str, context: str, fallback: str) -> tuple[str, bool]:
    """Generate prose, but reject it wholesale (use ``fallback``) if it contains a
    number. Returns ``(text, was_fenced)``."""
    completion = llm.complete(
        [
            Message(
                "system",
                f"TASK: {task}\nWrite one short, professional paragraph. Use NO numbers.",
            ),
            Message("user", context),
        ],
        max_tokens=256,
    )
    text = completion.text.strip()
    if not text or contains_number(text):
        return fallback, True
    return text, False


def draft_dispute_letter(
    report: FindingsReport,
    book: ReceiptBook,
    *,
    provider_name: str,
    llm: LLMClient,
) -> DisputeLetter:
    presented = report.present(book)

    bullets: list[str] = []
    cited: list[str] = []
    figures: list[str] = []
    included: list[str] = []
    excluded: list[str] = []
    for finding in presented:
        delta = finding.delta
        if isinstance(delta, VerifiedFigure):
            citation = f" (per {finding.citation.title})" if finding.citation else ""
            bullets.append(
                f"  • {finding.title}: overcharge of {delta.display}{citation}. "
                f"[receipt {delta.receipt_id}]"
            )
            cited.append(delta.receipt_id)
            figures.append(delta.display)
            included.append(finding.finding_id)
        else:
            excluded.append(finding.finding_id)

    total = report.present_total(book)
    total_display = total.display if isinstance(total, VerifiedFigure) else None
    if total_display is not None:
        figures.append(total_display)

    # The LLM never sees a dollar figure — only counts.
    context = (
        f"The recipient is {provider_name}. There are {len(included)} disputed line(s)."
    )
    cover, fenced_cover = _fenced_prose(llm, "draft_cover", context, _SAFE_COVER)
    closing, fenced_closing = _fenced_prose(llm, "draft_closing", context, _SAFE_CLOSING)

    body_parts = ["To the billing department,", "", cover, ""]
    if bullets:
        body_parts.append("Itemized discrepancies:")
        body_parts.extend(bullets)
        body_parts.append("")
    if total_display is not None:
        body_parts.append(f"Total amount disputed: {total_display}.")
        body_parts.append("")
    body_parts.extend([closing, "", "Sincerely,", "[Your name]"])

    return DisputeLetter(
        subject=f"Billing dispute — statement {report.case_id}",
        body="\n".join(body_parts),
        cited_receipt_ids=tuple(cited),
        disputed_total_display=total_display,
        included_finding_ids=tuple(included),
        excluded_finding_ids=tuple(excluded),
        verified_figures=tuple(figures),
        prose_was_fenced=fenced_cover or fenced_closing,
    )


def clarify_question(cell: Cell) -> str:
    """A deterministic question for one low-confidence cell."""
    return (
        f"The value at {cell.span.locator} was read as {cell.raw!r} but could not be "
        f"confirmed. What is the correct value?"
    )
