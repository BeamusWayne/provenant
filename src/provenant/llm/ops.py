"""Agent operations — where the LLM is actually used, and tightly fenced.

* :func:`draft_dispute_letter` assembles the deliverable. The LLM writes only the
  cover and closing *prose*; every dollar figure and citation in the body is
  spliced in by code from verified receipts. A finding whose delta is quarantined
  is **excluded** from the letter — Provenant does not dispute what it cannot
  prove — and reported separately.
* :func:`clarify_question` is fully deterministic: a question about a number is
  templated, never phrased by a model, so the model is never in a position to
  nudge a money value.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from provenant.core.display_contract import VerifiedFigure
from provenant.core.receipts import ReceiptBook
from provenant.domain.casefile import Cell
from provenant.domain.findings import FindingsReport
from provenant.llm.base import LLMClient, Message

__all__ = ["DisputeLetter", "clarify_question", "draft_dispute_letter"]


class DisputeLetter(BaseModel):
    model_config = ConfigDict(frozen=True)

    subject: str
    body: str
    cited_receipt_ids: tuple[str, ...]
    disputed_total_display: str | None
    included_finding_ids: tuple[str, ...]
    excluded_finding_ids: tuple[str, ...]


def _prose(llm: LLMClient, task: str, context: str) -> str:
    completion = llm.complete(
        [
            Message("system", f"TASK: {task}\nWrite one short, professional paragraph."),
            Message("user", context),
        ],
        max_tokens=256,
    )
    return completion.text.strip()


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
            included.append(finding.finding_id)
        else:
            excluded.append(finding.finding_id)

    total = report.present_total(book)
    total_display = total.display if isinstance(total, VerifiedFigure) else None

    context = (
        f"The recipient is {provider_name}. There are {len(included)} disputed line(s)"
        + (f" totalling {total_display}." if total_display else ".")
    )
    cover = _prose(llm, "draft_cover", context)
    closing = _prose(llm, "draft_closing", context)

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
    )


def clarify_question(cell: Cell) -> str:
    """A deterministic question for one low-confidence cell."""
    return (
        f"The value at {cell.span.locator} was read as {cell.raw!r} but could not be "
        f"confirmed. What is the correct value?"
    )
