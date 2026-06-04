# ADR-0003 — The Proof-Receipt display contract (and its honest scope)

**Status:** accepted · **Date:** 2026-06

## Context

ADR-0002 makes every Provenant-derived number a signed receipt. But a guarantee
is only as strong as its weakest exit: if some code path can still push a raw
number to the UI, the promise leaks. The boundary needs to be enforced by
construction, not by discipline.

## Decision

A figure may reach the user in **exactly one of two shapes**, produced by
`core/display_contract.py`:

- `VerifiedFigure` — backed by a receipt that verifies under our signer and whose
  output equals the figure; carries the `receipt_id` so the UI can open the Proof
  Receipt card.
- `QuarantinedFigure` — *everything else* (no receipt, failed signature, or a
  claim that disagrees with its receipt): rendered as a grey "cannot verify" chip
  with a reason, **never as a confident fact**.

There is no third shape and no raw-`Decimal` shape. Code that shows a number must
route it through `present()` / `present_claim()`. The adversarial path
(`present_claim`) is what catches "the model asserted a number it cannot back" —
it quarantines on any mismatch.

## Honest scope (the load-bearing caveat)

A verified figure proves **arithmetic fidelity + provenance**. It does **not**
prove:

- that an input cell was OCR'd/extracted correctly (guarded by per-cell
  confidence + the clarify interrupt — low-confidence cells are never guessed),
- that the right rule was selected (guarded by small, versioned, **cited** rule
  packs and the Verifier's `NEEDS_HUMAN` verdict for rule-dependent findings).

This is stated loudly in the README and the UI, output is framed as "evidence to
review with a professional", and nothing is sent without human approval. The
signed hash is a fidelity-and-provenance guarantee, not a claim of domain
omniscience.

## Consequences

- The verifier and the UI cannot be tricked into presenting an unbacked number;
  the worst case is an honest "cannot verify".
- "Honest failure" (a visible quarantine) is treated as a feature, not a bug — it
  is the behaviour that makes the verified figures trustworthy.
