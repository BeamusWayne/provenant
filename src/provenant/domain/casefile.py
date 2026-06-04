"""The typed case file — what a document becomes after extraction.

Every value a human typed onto a bill is captured as a :class:`Cell`: the raw
text, the parsed Decimal (or ``None`` if it could not be parsed), the
:class:`~provenant.core.receipts.SourceSpan` it came from, and an extraction
*confidence*. Confidence is first-class because it drives the clarify gate: a
low-confidence cell is never silently guessed — it pauses the graph and asks the
user (see :mod:`provenant.graph`). Cells are the bridge between messy documents
and the receipt engine, which will only consume span-cited source values.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from provenant.core.receipts import SourceSpan

__all__ = ["CaseFile", "Cell", "DocType", "LineItem"]

DocType = Literal["medical_bill", "eob", "invoice", "generic"]


class Cell(BaseModel):
    """One extracted value, with provenance and how sure we are of it."""

    model_config = ConfigDict(frozen=True)

    raw: str
    value: Decimal | None
    span: SourceSpan
    confidence: float = 1.0

    @property
    def is_parsed(self) -> bool:
        return self.value is not None

    @property
    def needs_clarification(self) -> bool:
        return self.value is None or self.confidence < 1.0


class LineItem(BaseModel):
    """A single billed line. ``amount`` is what the bill *claims*; the auditor
    recomputes ``qty * unit_price`` and compares."""

    model_config = ConfigDict(frozen=True)

    line_id: str
    description: str
    code: str | None = None
    qty: Cell
    unit_price: Cell
    amount: Cell
    service_date: str | None = None

    def min_confidence(self) -> float:
        return min(self.qty.confidence, self.unit_price.confidence, self.amount.confidence)


class CaseFile(BaseModel):
    """A whole document, extracted and typed."""

    model_config = ConfigDict(frozen=True)

    case_id: str
    doc_id: str
    doc_type: DocType
    currency: str = "USD"
    line_items: tuple[LineItem, ...] = Field(default_factory=tuple)
    claimed_subtotal: Cell | None = None
    claimed_tax: Cell | None = None
    claimed_total: Cell | None = None

    def all_cells(self) -> tuple[Cell, ...]:
        cells: list[Cell] = []
        for li in self.line_items:
            cells.extend((li.qty, li.unit_price, li.amount))
        cells.extend(c for c in (self.claimed_subtotal, self.claimed_tax, self.claimed_total) if c)
        return tuple(cells)

    def min_confidence(self) -> float:
        cells = self.all_cells()
        return min((c.confidence for c in cells), default=1.0)

    def low_confidence_cells(self, threshold: float) -> tuple[Cell, ...]:
        return tuple(c for c in self.all_cells() if c.confidence < threshold or c.value is None)
