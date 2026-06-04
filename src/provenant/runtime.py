"""Composition root — assemble a runnable audit graph from settings.

Wires the deterministic engine (under a *stable* signing key so receipts created
before a restart still verify after it), the model-agnostic LLM gateway with its
budget, the active rule packs, the durable audit ledger, and the SQLite
checkpointer into one :class:`AuditGraph`. The API and CLI both build their world
here so behaviour is identical across entry points.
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
from provenant.llm.gateway import budget_from_settings, build_gateway
from provenant.obs.tracing import build_on_call
from provenant.rules.registry import load_packs

__all__ = ["Runtime", "build_runtime", "runtime_paths"]


@dataclass(frozen=True, slots=True)
class RuntimePaths:
    db_path: Path
    key_path: Path
    ledger_path: Path


def runtime_paths(settings: Settings) -> RuntimePaths:
    url = settings.db.url
    if url.startswith("sqlite:///"):
        db_path = Path(url.removeprefix("sqlite:///"))
    else:  # non-sqlite DBs still keep local sidecar files for key + ledger
        db_path = Path("data/runtime/provenant.db")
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
    graph: AuditGraph
    deps: AuditDeps
    paths: RuntimePaths


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or get_settings()
    paths = runtime_paths(settings)

    signer = ReceiptSigner(load_signing_key(settings, paths))
    engine = ComputeEngine(signer)
    budget = budget_from_settings(settings)
    llm = build_gateway(settings, budget, on_call=build_on_call(settings))
    packs = load_packs(settings.rules.packs)
    ledger = AuditLedger(JsonlLedgerStore(paths.ledger_path))

    deps = AuditDeps(
        engine=engine,
        llm=llm,
        packs=packs,
        ledger=ledger,
        budget=budget,
        tolerance=Decimal(settings.rules.reconciliation_tolerance_usd),
        clarify_threshold=1.0,
    )
    graph = AuditGraph(deps, SqliteCheckpointer(paths.db_path))
    return Runtime(settings=settings, graph=graph, deps=deps, paths=paths)
