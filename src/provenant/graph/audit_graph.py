"""The durable audit orchestrator.

A small, explicit state machine — not a generic engine — that advances an
:class:`AuditState` one node at a time and checkpoints after every step. Two
nodes pause the run by setting a :class:`PendingInterrupt` (the clarify gate and
the approval gate); :meth:`AuditGraph.resume` supplies the human's answer and
continues. Because the state is checkpointed and the receipts are content-
addressed under a stable key, the run survives a process restart at any node, and
the dispatch effect is idempotent — resuming after a crash never sends twice.

The node functions are deliberately framework-free so they could be lifted into
LangGraph's ``StateGraph`` with ``interrupt()`` unchanged (see ADR-0001); the
native runner keeps the default install dependency-free and the durability story
demonstrable without a database server.
"""

from __future__ import annotations

from provenant.graph.checkpoint import Checkpointer, MemoryCheckpointer
from provenant.graph.nodes import (
    AuditDeps,
    node_audit,
    node_draft,
    node_finalize,
    node_guardrail_and_extract,
    node_verify,
)
from provenant.graph.state import AuditState, AuditStatus, InterruptKind
from provenant.llm.budget import BudgetExceededError

__all__ = ["AuditGraph"]


class AuditGraph:
    def __init__(self, deps: AuditDeps, checkpointer: Checkpointer | None = None) -> None:
        self.deps = deps
        self.checkpointer = checkpointer or MemoryCheckpointer()

    def start(
        self,
        *,
        thread_id: str,
        case_id: str,
        upload: dict[str, object],
        provider_name: str = "the provider",
    ) -> AuditState:
        state = AuditState(
            thread_id=thread_id,
            case_id=case_id,
            status=AuditStatus.CREATED,
            upload=dict(upload),
            provider_name=provider_name,
            ledger_head=self.deps.ledger.head_hash,
        )
        self.checkpointer.save(state)
        return self._run(state)

    def load(self, thread_id: str) -> AuditState | None:
        return self.checkpointer.load(thread_id)

    def resume(
        self,
        thread_id: str,
        *,
        clarification: str | None = None,
        approved: bool | None = None,
    ) -> AuditState:
        state = self.checkpointer.load(thread_id)
        if state is None:
            raise KeyError(f"no checkpoint for thread {thread_id!r}")
        if state.pending is None:
            return state  # already running to completion elsewhere / nothing to resume

        if state.pending.kind == InterruptKind.CLARIFY:
            state = self._resume_clarify(state, clarification)
        else:
            state = self._resume_approval(state, approved)
        self.checkpointer.save(state)
        return self._run(state)

    def _resume_clarify(self, state: AuditState, clarification: str | None) -> AuditState:
        if clarification is None:
            raise ValueError("this run is awaiting a clarification value")
        assert state.pending is not None and state.pending.clarify is not None
        span_id = state.pending.clarify.span_id
        clar = {**state.clarifications, span_id: clarification}
        return (
            state.model_copy(
                update={"clarifications": clar, "pending": None, "status": AuditStatus.CREATED}
            )
            .with_event("clarify", "resolved", f"Clarified {span_id} = {clarification!r}")
        )

    def _resume_approval(self, state: AuditState, approved: bool | None) -> AuditState:
        if approved is None:
            raise ValueError("this run is awaiting an approval decision")
        verb = "approved" if approved else "declined"
        return state.model_copy(update={"approved": approved, "pending": None}).with_event(
            "approval", verb, f"You {verb} exporting the dispute letter"
        )

    def _run(self, state: AuditState) -> AuditState:
        while not state.is_terminal and state.pending is None:
            try:
                state = self._step(state)
            except BudgetExceededError as exc:
                state = state.model_copy(
                    update={"status": AuditStatus.HALTED_BUDGET, "error": str(exc), "pending": None}
                ).with_event("budget", "halted", str(exc))
            except Exception as exc:  # surface, never crash the loop
                state = state.model_copy(
                    update={"status": AuditStatus.FAILED, "error": str(exc), "pending": None}
                ).with_event("error", "failed", str(exc))
            state = state.model_copy(
                update={
                    "ledger_head": self.deps.ledger.head_hash,
                    "cost": self.deps.budget.snapshot(),
                }
            )
            self.checkpointer.save(state)
        return state

    def _step(self, state: AuditState) -> AuditState:
        status = state.status
        if status in (AuditStatus.CREATED, AuditStatus.AWAITING_CLARIFICATION):
            return node_guardrail_and_extract(state, self.deps)
        if status == AuditStatus.AUDITING:
            return node_audit(state, self.deps).model_copy(update={"status": AuditStatus.VERIFYING})
        if status == AuditStatus.VERIFYING:
            return node_verify(state, self.deps).model_copy(update={"status": AuditStatus.DRAFTING})
        if status == AuditStatus.DRAFTING:
            return node_draft(state, self.deps)
        if status == AuditStatus.AWAITING_APPROVAL:
            if state.pending is not None:  # not yet resumed; should not happen in _run
                return state
            return node_finalize(state, self.deps)
        return state.model_copy(
            update={"status": AuditStatus.FAILED, "error": f"unexpected status {status}"}
        )
