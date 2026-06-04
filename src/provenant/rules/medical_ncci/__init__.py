"""The medical NCCI rule pack: unbundling detection for US medical bills.

This is the flagship vertical "skin" over the universal arithmetic core. It
contributes one check (:class:`NcciUnbundlingCheck`) and a citable corpus built
from the illustrative edit subset in :mod:`edits`. Activate it via
``PROVENANT_RULES__PACKS=universal,medical_ncci``.
"""

from __future__ import annotations

from provenant.rules.base import Check, Rule, RulePack
from provenant.rules.medical_ncci.checks import NcciUnbundlingCheck
from provenant.rules.medical_ncci.edits import NCCI_EDITS, NCCI_VERSION

__all__ = ["MedicalNcciPack", "load"]


def _corpus() -> tuple[Rule, ...]:
    return tuple(
        Rule(
            rule_id=edit.edit_id,
            pack="medical_ncci",
            pack_version=NCCI_VERSION,
            title=f"NCCI PTP edit {edit.column1}/{edit.column2}: "
            f"{edit.column2_label} bundled into {edit.column1_label}",
            source="CMS NCCI PTP edits (illustrative subset — not the licensed table)",
            text=edit.rationale,
            keywords=(
                "unbundling",
                "bundled",
                "ncci",
                edit.column1,
                edit.column2,
                edit.column1_label.lower(),
                edit.column2_label.lower(),
            ),
        )
        for edit in NCCI_EDITS
    )


class MedicalNcciPack:
    name = "medical_ncci"
    version = NCCI_VERSION

    def rules(self) -> tuple[Rule, ...]:
        return _corpus()

    def checks(self) -> tuple[Check, ...]:
        return (NcciUnbundlingCheck(),)


def load() -> RulePack:
    return MedicalNcciPack()
