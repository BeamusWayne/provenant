# ADR-0004 — Per-session cost ceiling with a hard kill-switch

[English](#english) · [中文](#中文)

<a name="english"></a>

**Status:** accepted · **Date:** 2026-06

## Context

An agent that loops can run an unbounded token bill — OWASP LLM10 (unbounded
consumption). For a consumer product this is both a cost risk and a trust
problem: a user should be able to *see* that the agent runs under a cap.

## Decision

Every audit gets its own `SessionBudget` (USD + token ceilings). The LLM
**gateway** is the single choke point for model calls and:

- checks the budget **before** dispatch (refuses to start an unaffordable call,
  raising `BudgetExceededError`), and
- attributes a cost **after** (provider-reported when available, else estimated
  from a pricing table), and
- fires an `on_call` hook so observability and the cockpit's cost meter see every
  call uniformly.

Budgets are **per-session**, not global, so one audit's spend can never bleed
into another's. On resume (after an interrupt or a restart) the budget is
hydrated from the checkpointed cost snapshot, so the meter stays cumulative.

When the ceiling trips, the graph surfaces a `HALTED_BUDGET` status — a stopped
run, not a runaway one.

## Why estimate cost even offline

The default replay provider makes no paid call, but the cost meter still shows an
*estimated* spend (tokens × list price) so the kill-switch is demonstrable
without spending real money. It is labelled an estimate; the LiteLLM path uses the
provider's reported cost when present.

## Consequences

- The cost meter is a first-class trust widget in the cockpit, not backend
  plumbing.
- Cost attribution is centralized: one place computes it, one hook exports it.

---

<a name="中文"></a>

## 中文 · 每会话成本上限与硬熔断

**背景。** 会循环的智能体能把 token 账单跑到天上 —— OWASP LLM10（无界消耗）。对一个 C 端产品，这既是成本风险也是信任问题：用户应当能*看到*智能体在一个上限内运行。

**决策。** 每次审计有自己的 `SessionBudget`（USD + token 上限）。LLM **网关**是模型调用唯一的口子，它：① 在派发**前**检查预算（前瞻式：拒绝一个负担不起的调用，抛 `BudgetExceededError`）；② 在**后**归账（有就用提供方报的成本，否则按价格表估算）；③ 触发 `on_call` 钩子，让可观测和成本表统一看到每次调用。预算是**每会话**的，不是全局，所以一次审计的花费绝不会串到另一次。恢复时（中断或重启后）预算从检查点的成本快照水合，使成本表跨中断累计。上限触发时图给出 `HALTED_BUDGET` 状态 —— 是停下，不是跑飞。

**为什么离线也估成本。** 默认 replay 提供方不打付费 API，但成本表仍显示一个*估算*花费（token × 列表价），这样无需真花钱也能演示熔断。它被明确标为估算；LiteLLM 路径在有时用提供方报的真实成本。

**后果。** 成本表是驾驶舱里的一等**信任部件**，而非后端管道；成本归账被集中化：一处计算、一个钩子导出。
