"""An illustrative, versioned subset of NCCI Procedure-to-Procedure (PTP) edits.

**Honest scope (read this).** This is a small, hand-curated, clearly-labelled
*subset* for demonstration and evaluation. It is NOT the licensed CMS National
Correct Coding Initiative table. A real deployment must load the official,
quarterly-updated CMS edits. Provenant's architecture treats this pack as one
swappable, versioned rule source precisely so the authoritative table can drop in
without touching the engine. Findings are framed as "evidence to review with a
professional", never as a coding determination.

An NCCI PTP edit names a Column 1 (comprehensive) code that already includes a
Column 2 (component) code. Billing both on the same day "unbundles" the component
and overstates the charge, unless an appropriate modifier documents a distinct
service.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["NCCI_EDITS", "NCCI_VERSION", "NcciEdit", "find_edit"]

NCCI_VERSION = "2026Q2-illustrative"


@dataclass(frozen=True, slots=True)
class NcciEdit:
    column1: str
    column1_label: str
    column2: str
    column2_label: str
    rationale: str
    modifier_allowed: bool

    @property
    def edit_id(self) -> str:
        return f"ncci.{self.column1}.{self.column2}"


# Illustrative pairs chosen to resemble well-known real bundling relationships.
NCCI_EDITS: tuple[NcciEdit, ...] = (
    NcciEdit(
        column1="80053",
        column1_label="Comprehensive metabolic panel",
        column2="80048",
        column2_label="Basic metabolic panel",
        rationale=(
            "The comprehensive metabolic panel (80053) already includes every analyte "
            "of the basic metabolic panel (80048); billing both unbundles the basic panel."
        ),
        modifier_allowed=False,
    ),
    NcciEdit(
        column1="80053",
        column1_label="Comprehensive metabolic panel",
        column2="82040",
        column2_label="Albumin, serum",
        rationale="Serum albumin (82040) is a component analyte of panel 80053.",
        modifier_allowed=False,
    ),
    NcciEdit(
        column1="93000",
        column1_label="Electrocardiogram, complete",
        column2="93005",
        column2_label="Electrocardiogram, tracing only",
        rationale=(
            "The complete ECG (93000) includes the tracing (93005) and the "
            "interpretation; the tracing is not separately payable."
        ),
        modifier_allowed=False,
    ),
    NcciEdit(
        column1="29881",
        column1_label="Knee arthroscopy with meniscectomy",
        column2="29870",
        column2_label="Knee arthroscopy, diagnostic",
        rationale=(
            "A diagnostic knee arthroscopy (29870) is bundled into a surgical knee "
            "arthroscopy (29881) performed in the same compartment."
        ),
        modifier_allowed=True,
    ),
    NcciEdit(
        column1="45380",
        column1_label="Colonoscopy with biopsy",
        column2="45378",
        column2_label="Colonoscopy, diagnostic",
        rationale=(
            "A diagnostic colonoscopy (45378) is included in a colonoscopy with biopsy "
            "(45380) during the same session."
        ),
        modifier_allowed=True,
    ),
    NcciEdit(
        column1="99214",
        column1_label="Office visit, established patient, moderate",
        column2="36415",
        column2_label="Routine venipuncture",
        rationale=(
            "Routine venipuncture (36415) is generally bundled into the office visit "
            "evaluation and management service."
        ),
        modifier_allowed=True,
    ),
)


def find_edit(code_a: str, code_b: str) -> NcciEdit | None:
    """Return the edit if ``{code_a, code_b}`` form a Column1/Column2 pair."""
    pair = {code_a, code_b}
    for edit in NCCI_EDITS:
        if {edit.column1, edit.column2} == pair:
            return edit
    return None
