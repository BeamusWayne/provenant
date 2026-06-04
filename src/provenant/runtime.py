"""Composition root — assemble runnable audit sessions from settings.

The *shared* world (deterministic engine under a stable signing key, rule packs,
the append-only audit ledger, the durable checkpointer) is built once. Each audit
gets its own :class:`~provenant.llm.budget.SessionBudget` and LLM gateway so one
session's spend can never bleed into another's. On resume, the budget is hydrated
from the checkpointed cost snapshot so the cost meter stays cumulative across the
interrupt (and across a process restart).
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from provenant.config import Settings, get_settings
from provenant.core.compute import ComputeEngine
from provenant.core.ledger import AuditLedger, JsonlLedgerStore
from provenant.core.receipts import ReceiptSigner, SigningKey
from provenant.graph.audit_graph import AuditGraph
from provenant.graph.checkpoint import SqliteCheckpointer
from provenant.graph.nodes import AuditDeps
from provenant.graph.state import AuditState
from provenant.llm.gateway import budget_from_settings, build_gateway
from provenant.obs.tracing import build_on_call
from provenant.rules.base import RulePack
from provenant.rules.registry import load_packs

__all__ = ["Runtime", "RuntimePaths", "build_runtime", "runtime_paths"]


@dataclass(frozen=True, slots=True)
class RuntimePaths:
    db_path: Path
    key_path: Path
    ledger_path: Path


def runtime_paths(settings: Settings) -> RuntimePaths:
    url = settings.db.url
    db_path = Path(url.removeprefix("sqlite:///")) if url.startswith("sqlite:///") else Path(
        "data/runtime/provenant.db"
    )
    runtime_dir = db_path.parent
    return RuntimePaths(
        db_path=db_path,
        key_path=runtime_dir / "signing.key",
        ledger_path=runtime_dir / "audit-ledger.jsonl",
    )


def load_signing_key(settings: Settings, paths: RuntimePaths) -> SigningKey:
    """Resolve a stable signing key: explicit config > persisted file > new + persisted."""
    if settings.receipts.signing_key:
        return SigningKey.from_hex(settings.receipts.signing_key)
    if paths.key_path.exists():
        return SigningKey.from_hex(paths.key_path.read_text(encoding="utf-8").strip())
    paths.key_path.parent.mkdir(parents=True, exist_ok=True)
    hex_key = secrets.token_hex(32)
    paths.key_path.write_text(hex_key, encoding="utf-8")
    return SigningKey.from_hex(hex_key)


@dataclass(slots=True)
class Runtime:
    settings: Settings
    engine: ComputeEngine
    packs: tuple[RulePack, ...]
    ledger: AuditLedger
    checkpointer: SqliteCheckpointer
    paths: RuntimePaths

    def _session_graph(self, *, hydrate_from: AuditState | None = None) -> AuditGraph:
        budget = budget_from_settings(self.settings)
        if hydrate_from is not None and hydrate_from.cost:
            budget.hydrate(hydrate_from.cost)
        llm = build_gateway(self.settings, budget, on_call=build_on_call(self.settings))
        deps = AuditDeps(
            engine=self.engine,
            llm=llm,
            packs=self.packs,
            ledger=self.ledger,
            budget=budget,
            tolerance=Decimal(self.settings.rules.reconciliation_tolerance_usd),
            faithfulness_threshold=self.settings.obs.faithfulness_alert_threshold,
        )
        return AuditGraph(deps, self.checkpointer)

    def load(self, thread_id: str) -> AuditState | None:
        return self.checkpointer.load(thread_id)

    def start(
        self,
        *,
        thread_id: str,
        case_id: str,
        upload: dict[str, object],
        provider_name: str = "the provider",
    ) -> AuditState:
        return self._session_graph().start(
            thread_id=thread_id, case_id=case_id, upload=upload, provider_name=provider_name
        )

    def resume(
        self,
        thread_id: str,
        *,
        clarification: str | None = None,
        approved: bool | None = None,
    ) -> AuditState:
        prior = self.checkpointer.load(thread_id)
        graph = self._session_graph(hydrate_from=prior)
        return graph.resume(thread_id, clarification=clarification, approved=approved)


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or get_settings()
    paths = runtime_paths(settings)
    signer = ReceiptSigner(load_signing_key(settings, paths))
    return Runtime(
        settings=settings,
        engine=ComputeEngine(signer),
        packs=load_packs(settings.rules.packs),
        ledger=AuditLedger(JsonlLedgerStore(paths.ledger_path)),
        checkpointer=SqliteCheckpointer(paths.db_path),
        paths=paths,
    )
