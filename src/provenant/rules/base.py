"""Rule-pack abstraction — the pluggable, versioned, cited audit logic.

A **check** is a deterministic detector. It reads a :class:`CaseFile`, uses the
:class:`~provenant.core.compute.ComputeEngine` to derive every number it needs
(so each figure it produces carries a receipt), and returns :class:`Finding`\\s.
A check never asks an LLM for arithmetic — the LLM's job in the graph is to
*plan* which checks apply and to *draft* language, not to compute.

A **rule pack** bundles a set of checks with a small, versioned, citable corpus
of :class:`Rule`\\s used both for retrieval (agentic RAG) and for the
click-through citations attached to findings. Packs are discovered by name
(:mod:`provenant.rules.registry`), so adding a vertical is adding a package, not
editing the core — which is the whole "the rule-pack abstraction is real" claim.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from provenant.domain.findings import RuleCitation

if TYPE_CHECKING:
    from decimal import Decimal

    from provenant.core.compute import ComputeEngine
    from provenant.core.receipts import ProofReceipt
    from provenant.domain.casefile import CaseFile
    from provenant.domain.findings import Finding

__all__ = ["AuditContext", "Check", "CheckOutput", "Rule", "RulePack"]


@dataclass(frozen=True, slots=True)
class Rule:
    """One citable rule in a pack's corpus (also a retrieval document)."""

    rule_id: str
    pack: str
    pack_version: str
    title: str
    source: str
    text: str
    keywords: tuple[str, ...] = ()

    def as_document(self) -> str:
        """The text indexed by the retriever."""
        return f"{self.title}\n{self.text}\nkeywords: {', '.join(self.keywords)}"

    def to_citation(self) -> RuleCitation:
        return RuleCitation(
            rule_id=self.rule_id,
            pack=self.pack,
            pack_version=self.pack_version,
            title=self.title,
            source=self.source,
        )


@dataclass(frozen=True, slots=True)
class AuditContext:
    """Everything a check is allowed to touch. Immutable; checks return outputs."""

    casefile: CaseFile
    engine: ComputeEngine
    tolerance: Decimal


@dataclass(frozen=True, slots=True)
class CheckOutput:
    """A check's result: the findings it raised and the receipts they depend on."""

    findings: tuple[Finding, ...] = ()
    receipts: tuple[ProofReceipt, ...] = field(default_factory=tuple)

    @staticmethod
    def empty() -> CheckOutput:
        return CheckOutput((), ())


@runtime_checkable
class Check(Protocol):
    id: str
    finding_type: str

    def run(self, ctx: AuditContext) -> CheckOutput: ...


@runtime_checkable
class RulePack(Protocol):
    name: str
    version: str

    def rules(self) -> tuple[Rule, ...]: ...

    def checks(self) -> tuple[Check, ...]: ...
