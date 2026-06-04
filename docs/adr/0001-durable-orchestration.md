# ADR-0001 — Durable orchestration: a native graph, LangGraph-shaped

[English](#english) · [中文](#中文)

<a name="english"></a>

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

---

<a name="中文"></a>

## 中文 · 持久化编排：LangGraph 形态的原生图

**背景。** 审计是较长的多步流程，要两次为人类暂停（澄清、审批），还要能在进程中途重启而不丢状态、不重复发信。这正是 LangGraph（持久状态、检查点、`interrupt()`）的领域，且它是部署最广的开源 agent 框架，用它本身也是招聘信号。

**决策。** 默认实现一个**小而显式的原生状态机**（`provenant.graph`）：可序列化 `AuditState`、每步检查点、可插拔检查点存储（默认 SQLite）、两道以 `PendingInterrupt` 暂停的中断、节点保持**与框架无关**（`(state, deps) -> state`，可原样抬进 LangGraph 的 `StateGraph`）。LangGraph 列为可选 extra + 文档化的生产路径。

**为什么不直接用 LangGraph。** ① 零依赖默认 —— 一条 `docker compose up` 就能跑（含崩溃恢复），无需额外服务或图框架，演示与测试自包含。② 深度信号 —— 自己造持久化执行原语（内容寻址收据 + 幂等哈希链账本）展示的是框架之下的"为什么"，而非仅会用。③ 无锁定 —— 编排边界就一个文件，日后换 LangGraph/Temporal/DBOS 是替换而非重写。

**后果。** 搜 `langgraph` 关键字的评审者会看到它被讨论 + 作为 extra 接好，而非默认使用 —— 这是有意取舍，已在此说明。原生运行器自己必须把持久性做对，由一个端到端"杀进程再恢复、断言只派发一次"的测试守护。
