# ADR-0001 — Durable orchestration: a native graph, LangGraph-shaped

**Status:** accepted · **Date:** 2026-06

## Context

The audit is a long-ish, multi-step flow that must pause for a human twice (a
low-confidence clarify gate and a pre-dispatch approval gate) and survive a
process restart mid-run without losing state or re-sending a dispute letter. This
is exactly the territory LangGraph targets (durable state, checkpointing,
`interrupt()`), and LangGraph is the most-deployed open agent framework, so using
it is also a hiring signal.

## Decision

Ship a **small, explicit native state machine** as the default orchestrator
(`provenant.graph`), with:

- a fully serializable `AuditState` (pydantic) checkpointed after every node,
- a pluggable checkpointer (SQLite default, in-memory for tests, Postgres-ready),
- two interrupts modeled as a `PendingInterrupt` the run pauses on, resumed via
  `AuditGraph.resume(...)`,
- node functions kept **framework-free** (`(state, deps) -> state`) so they can
  be lifted into a LangGraph `StateGraph` with `interrupt()` unchanged.

LangGraph is listed as an optional extra and the documented production path; the
nodes are written to port directly.

## Why not just use LangGraph

- **Zero-dependency default.** The whole product — including durable
  crash-resume — runs from `docker compose up` with no extra service and no graph
  framework, which keeps the demo and the test suite self-contained.
- **Depth signal.** Building the durable-execution primitive (content-addressed
  receipts under a stable key + an idempotent, hash-chained effect ledger) shows
  the *why* under the framework, not just its use. The effect-ledger idea is
  carried forward from the author's `trace-vault`.
- **No lock-in.** The orchestration boundary is one file; adopting LangGraph,
  Temporal, or DBOS later is a swap, not a rewrite.

## Consequences

- A reviewer who greps for `langgraph` sees it discussed and wired as an extra,
  not used by default. That trade-off is deliberate and stated here.
- The native runner must get durability right itself; it is covered by an
  end-to-end "kill the process and resume" test asserting single dispatch.
