# ADR-0002 — The LLM may not do arithmetic

**Status:** accepted · **Date:** 2026-06

## Context

The product's promise is that every number is *provable*. An LLM that emits a
dollar figure — even a correct-looking one — cannot offer proof; it can only be
plausible. For a tool a person uses to dispute real money, plausible is not good
enough, and "the model is usually right at math now" is not a guarantee.

## Decision

The LLM is **structurally forbidden from producing a number.** All arithmetic
flows through a single chokepoint:

1. A closed **formula registry** (`core/formulas.py`) — a finite whitelist of
   pure functions over `Decimal` (line total, sum, difference, percent-of, …).
   There is no `eval`, no LLM-authored code, nothing to sandbox-escape.
2. A **compute engine** (`core/compute.py`) that applies a `formula_id` to
   operands (each carrying provenance) and returns a **signed Proof Receipt** —
   never a bare number.
3. A **display contract** (ADR-0003) that refuses to render any figure not backed
   by a verifying receipt.

The LLM's only jobs are *language*: phrasing and the prose of a dispute letter
(every figure in which is spliced in from a receipt, never generated).

## Why a whitelist, not a code sandbox

A sandboxed Python interpreter running model-authored code is the usual "let the
agent compute" pattern, and it is a *weaker* guarantee: you are now defending a
code-execution boundary. A closed registry of audited pure formulas has **no
arbitrary-code surface at all** — the set of operations is finite and reviewable
on one screen. That is both safer and easier to argue.

## Honest scope

A receipt proves the **arithmetic was performed faithfully over the bound
inputs**. It does *not* prove the inputs were extracted correctly or that the
right formula/rule was chosen. Those are guarded separately (extraction
confidence + the clarify gate; small, versioned, cited rule packs; the Verifier's
`NEEDS_HUMAN` verdict for rule-dependent findings). See ADR-0003.

## Consequences

- Money is `Decimal` everywhere; floats are rejected at the boundary.
- Adding a computation means adding a reviewed formula, not prompt-tuning a model.
- The guarantee is checkable ("is this number right?" is decidable), which is why
  the eval gate can use an objective scorer instead of an LLM judge.
