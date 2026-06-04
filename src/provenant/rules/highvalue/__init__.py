"""Example rule pack (see docs/tutorials/05-extending.md).

Not active by default. Enable with
``PROVENANT_RULES__PACKS=universal,medical_ncci,highvalue``.
"""

from __future__ import annotations

from provenant.rules.base import Check, Rule, RulePack
from provenant.rules.highvalue.checks import HighValueLineCheck

__all__ = ["HighValuePack", "load"]

_VERSION = "2026.06.0"
_RULES: tuple[Rule, ...] = (
    Rule(
        rule_id="highvalue.large_line",
        pack="highvalue",
        pack_version=_VERSION,
        title="Large single-line charges warrant review",
        source="Provenant example pack",
        text="A single line above the review threshold should be double-checked.",
        keywords=("large", "review", "threshold"),
    ),
)


class HighValuePack:
    name = "highvalue"
    version = _VERSION

    def rules(self) -> tuple[Rule, ...]:
        return _RULES

    def checks(self) -> tuple[Check, ...]:
        return (HighValueLineCheck(),)


def load() -> RulePack:
    return HighValuePack()
