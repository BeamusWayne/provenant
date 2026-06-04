"""Turn an uploaded document into a typed :class:`CaseFile`.

v1 consumes a structured ``upload`` dict (the shape the synthetic generator and
the UI both produce). Each value becomes a :class:`Cell` with a stable
:class:`SourceSpan` and a confidence: a value that fails to parse as a number is
*not* guessed — it is recorded as ``value=None`` with low confidence, which the
clarify gate later turns into a question to the user.

Real OCR / layout extraction (e.g. via the candidate's MinerU experience) is a
documented, swappable backend behind this same ``upload`` contract; keeping v1 on
the structured path makes the public demo deterministic and PII-free.
"""

from __future__ import annotations

from typing import Any, get_args

from provenant.core.money import D, MoneyError
from provenant.core.receipts import SourceSpan
from provenant.domain.casefile import CaseFile, Cell, DocType, LineItem

__all__ = ["ExtractionError", "extract", "raw_text"]

_LOW_CONFIDENCE = 0.3
_VALID_DOC_TYPES = frozenset(get_args(DocType))


class ExtractionError(ValueError):
    """Raised when an upload is structurally unusable."""


def extract(upload: dict[str, Any], *, case_id: str) -> CaseFile:
    if not isinstance(upload.get("lines"), list) or not upload["lines"]:
        raise ExtractionError("upload has no line items")
    doc_id = str(upload.get("doc_id", case_id))
    doc_type = upload.get("doc_type", "generic")
    if doc_type not in _VALID_DOC_TYPES:
        doc_type = "generic"

    line_items = tuple(_line_item(doc_id, raw) for raw in upload["lines"])
    return CaseFile(
        case_id=case_id,
        doc_id=doc_id,
        doc_type=doc_type,  # validated against DocType above
        currency=str(upload.get("currency", "USD")),
        line_items=line_items,
        claimed_subtotal=_doc_cell(doc_id, "subtotal", upload.get("subtotal")),
        claimed_tax=_doc_cell(doc_id, "tax", upload.get("tax")),
        claimed_total=_doc_cell(doc_id, "total", upload.get("total")),
    )


def _line_item(doc_id: str, raw: dict[str, Any]) -> LineItem:
    line_id = str(raw["line_id"])
    return LineItem(
        line_id=line_id,
        description=str(raw.get("description", "")),
        code=(str(raw["code"]) if raw.get("code") else None),
        qty=_cell(doc_id, f"line:{line_id}:qty", f"line {line_id} · qty", raw.get("qty")),
        unit_price=_cell(
            doc_id,
            f"line:{line_id}:unit_price",
            f"line {line_id} · unit price",
            raw.get("unit_price"),
        ),
        amount=_cell(
            doc_id, f"line:{line_id}:amount", f"line {line_id} · amount", raw.get("amount")
        ),
        service_date=(str(raw["service_date"]) if raw.get("service_date") else None),
    )


def _cell(doc_id: str, span_id: str, locator: str, raw: Any) -> Cell:
    text = "" if raw is None else str(raw)
    try:
        value = D(text)
        confidence = 1.0
    except MoneyError:
        value = None
        confidence = _LOW_CONFIDENCE
    return Cell(
        raw=text,
        value=value,
        span=SourceSpan(span_id=span_id, doc_id=doc_id, locator=locator, text=text),
        confidence=confidence,
    )


def _doc_cell(doc_id: str, field_name: str, raw: Any) -> Cell | None:
    if raw is None:
        return None
    return _cell(doc_id, f"doc:{field_name}", field_name, raw)


def raw_text(upload: dict[str, Any]) -> str:
    """All human-readable text in an upload — what the pre-LLM guardrail scans."""
    parts: list[str] = [str(upload.get("provider", "")), str(upload.get("notes", ""))]
    for line in upload.get("lines", []):
        parts.append(str(line.get("description", "")))
    return "\n".join(p for p in parts if p)
