"""Discover rule packs by name.

A pack is a package under :mod:`provenant.rules` exposing a ``load() -> RulePack``
callable. Discovery is by convention, so shipping a new vertical means adding a
package and listing its name in ``PROVENANT_RULES__PACKS`` — the core never
changes. Names are validated to a safe identifier charset before import.
"""

from __future__ import annotations

import re
from importlib import import_module

from provenant.rules.base import RulePack

__all__ = ["UnknownPackError", "available_packs", "load_packs"]

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_BUILTIN = ("universal", "medical_ncci")


class UnknownPackError(ValueError):
    """Raised when a requested pack name is invalid or cannot be loaded."""


def available_packs() -> tuple[str, ...]:
    return _BUILTIN


def load_packs(names: list[str]) -> tuple[RulePack, ...]:
    packs: list[RulePack] = []
    for name in names:
        clean = name.strip()
        if not _NAME_RE.match(clean):
            raise UnknownPackError(f"invalid rule-pack name: {name!r}")
        try:
            module = import_module(f"provenant.rules.{clean}")
            loader = module.load
        except (ModuleNotFoundError, AttributeError) as exc:
            raise UnknownPackError(f"rule pack {clean!r} not found or has no load()") from exc
        packs.append(loader())
    return tuple(packs)
