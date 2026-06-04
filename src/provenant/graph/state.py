"""The serializable audit state — the single object the durable graph threads
through its nodes and checkpoints after every step.

Everything here is JSON-round-trippable (pydantic all the way down), including the
list of :class:`ProofReceipt`. The :class:`~provenant.core.receipts.ReceiptBook`
is *not* stored — it holds the secret signer — but is reconstructed from these
receipts plus the signer on resume (:meth:`AuditState.rebuild_book`). With a
stable signing key, receipts created before a crash still verify after it.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from provenant.core.receipts import ProofReceipt, ReceiptBook, ReceiptSigner
from provenant.domain.casefile import CaseFile
from provenant.domain.findings import FindingsReport
from provenant.llm.ops import DisputeLetter
from provenant.verify.verifier import VerificationReport

__all__ = [
    "TERMINAL_STATUSES",
    "AuditEvent",
    "AuditState",
    "AuditStatus",
    "ClarifyRequest",
    "InterruptKind",
    "PendingInterrupt",
]


class AuditStatus(StrEnum):
    CREATED = "created"
    AWAITING_CLARIFICATION = "awaiting_clarification"
    AUDITING = "auditing"
    VERIFYING = "verifying"
    DRAFTING = "drafting"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    DISPUTE_DECLINED = "dispute_declined"
    HALTED_BUDGET = "halted_budget"
    FAILED = "failed"


TERMINAL_STATUSES = frozenset(
    {
        AuditStatus.COMPLETED,
        AuditStatus.DISPUTE_DECLINED,
        AuditStatus.HALTED_BUDGET,
        AuditStatus.FAILED,
    }
)


class InterruptKind(StrEnum):
    CLARIFY = "clarify"
    APPROVAL = "approval"


class ClarifyRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    span_id: str
    locator: str
    raw: str
    question: str


class PendingInterrupt(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: InterruptKind
    message: str
    clarify: ClarifyRequest | None = None


class AuditEvent(BaseModel):
    """One entry on the cockpit timeline / SSE stream."""

    model_config = ConfigDict(frozen=True)

    seq: int
    node: str
    kind: str
    summary: str
    data: dict[str, Any] = Field(default_factory=dict)


class AuditState(BaseModel):
    """The whole run, serialized. Nodes return a new copy; they never mutate."""

    thread_id: str
    case_id: str
    status: AuditStatus
    upload: dict[str, Any]
    provider_name: str = "the provider"

    casefile: CaseFile | None = None
    receipts: tuple[ProofReceipt, ...] = ()
    findings: FindingsReport | None = None
    verification: VerificationReport | None = None
    letter: DisputeLetter | None = None

    guardrail_events: tuple[dict[str, Any], ...] = ()
    clarifications: dict[str, str] = Field(default_factory=dict)
    pending: PendingInterrupt | None = None
    approved: bool = False
    dispatched: bool = False

    events: tuple[AuditEvent, ...] = ()
    cost: dict[str, Any] = Field(default_factory=dict)
    ledger_head: str = ""
    error: str | None = None

    def rebuild_book(self, signer: ReceiptSigner) -> ReceiptBook:
        return ReceiptBook(signer, self.receipts)

    def with_event(self, node: str, kind: str, summary: str, **data: Any) -> AuditState:
        event = AuditEvent(seq=len(self.events), node=node, kind=kind, summary=summary, data=data)
        return self.model_copy(update={"events": (*self.events, event)})

    @property
    def is_terminal(self) -> bool:
        return self.status in TERMINAL_STATUSES
