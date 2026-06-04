# Architecture

Provenant is a durable, checkpointed audit graph wrapped in a glass-box cockpit.
The spine is the **trust kernel** — the only place a number can be born, always
paired with a signed receipt — and everything else is arranged so that no
un-receipted number can reach the user.

## Data flow

```
                         ┌───────────────────────── cockpit (React 19) ─────────────────────────┐
                         │  split-pane bill · streaming plan · click-to-verify Proof Receipt     │
                         │  cards · quarantine chips · clarify & approval gates · cost meter      │
                         └───────────────▲───────────────────────────────────────────────────────┘
                                  SSE events │ REST (start / clarify / approve / receipt)
┌──────────────────────────────────────────┴────────────────────────────────────────────────────┐
│ FastAPI  ──  view serialization applies the display contract (money = exact strings on the wire)│
└──────────────────────────────────────────┬────────────────────────────────────────────────────┘
                                            │
                        ┌───────────────────▼─────────────────────┐
                        │  AuditGraph (durable, checkpointed)      │   ← SQLite checkpointer
                        │                                          │   ← per-session budget
                        │  ingest+guardrail → extract → [clarify⏸] │   ← append-only hash-chained
                        │     → audit → verify → draft → [approve⏸]│      audit ledger (idempotent)
                        │     → finalize (export, idempotent)      │
                        └───┬─────────┬──────────┬─────────┬───────┘
                            │         │          │         │
            pre-LLM rails ──┘         │          │         └── LLM gateway (model-agnostic)
        injection (LLM01) +          │          │              replay (offline) | LiteLLM
        PII scrub (LLM02)            │          │              budget kill-switch (LLM10)
                                     │          │
                   rule packs ───────┘          └────── Verifier (independent)
              universal + medical_ncci                  verdicts re-derived from receipts
              (pluggable, versioned, cited)             SUPPORTED / NEEDS_HUMAN / QUARANTINED
                                     │
                       ┌─────────────▼──────────────── trust kernel ───────────────┐
                       │  compute engine → HMAC-signed Proof Receipts               │
                       │  closed formula whitelist (LLM cannot do arithmetic)       │
                       │  display contract: un-receipted figure → quarantine        │
                       └────────────────────────────────────────────────────────────┘
```

## Components (by package)

| Package | Responsibility |
|---|---|
| `core` | The trust kernel: exact money, signed Proof Receipts, the formula whitelist, the compute engine, the display contract, the hash-chained audit ledger. Pure, no heavy deps. |
| `domain` | Typed `CaseFile`/`Cell` (per-cell confidence + provenance) and receipt-backed `Finding`s. |
| `rules` | Pluggable `RulePack` protocol + registry; `universal` (arithmetic) and `medical_ncci` (unbundling) packs; the deterministic `run_audit` runner. |
| `extract` | Upload → typed `CaseFile`; synthetic PII-free bill generator (demo + bench substrate). |
| `retrieval` | Local hybrid BM25 + hashed-embedding retriever over the rule corpus (Qdrant-swappable). |
| `llm` | Model-agnostic gateway, offline replay provider, per-session budget, fenced agent ops (drafting). |
| `guardrails` | Pre-LLM injection + PII rails; post-LLM dispatch validation. Each tagged to an OWASP LLM-Top-10 id. |
| `verify` | The independent Verifier — verdicts re-derived from receipts, not LLM-judged. |
| `graph` | Serializable `AuditState`, checkpointer, nodes, and the durable orchestrator. |
| `obs` | OpenTelemetry GenAI spans + the numeric-faithfulness regression alert. |
| `api` | FastAPI app, SSE streaming, view serialization. |
| `mcp` | MCP server exposing the audit tools to other agents. |
| `runtime` | Composition root: stable signing key, shared engine/ledger/checkpointer, per-session graphs. |

## The two human-in-the-loop gates

1. **Clarify** — extraction yields a low-confidence cell (e.g. a garbled `qty`).
   The graph pauses (`interrupt`) and asks rather than guessing. Resume applies
   the correction and re-extracts.
2. **Approval** — before any dispatch, the graph pauses with the drafted letter.
   Nothing leaves without sign-off; "dispatch" is export-only (no auto-send).

## Durability

`AuditState` is checkpointed after every node. Receipts are content-addressed
under a **stable** signing key, so a receipt created before a crash still verifies
after a restart. The audit ledger is append-only, hash-chained, and idempotent:
resuming after a crash re-derives deterministically and **never dispatches twice**.

## Request lifecycle (HTTP)

```
POST /api/audits/start        → run to first interrupt → { thread_id, status }
GET  /api/audits/:id/stream   → SSE: timeline events unfold, then full state
POST /api/audits/:id/clarify  → resume past the clarify gate
POST /api/audits/:id/approve  → resume past the approval gate (export)
GET  /api/audits/:id/receipts/:rid → the Proof Receipt behind a figure
```
