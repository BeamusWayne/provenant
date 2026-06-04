# ADR-0004 — Per-session cost ceiling with a hard kill-switch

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
