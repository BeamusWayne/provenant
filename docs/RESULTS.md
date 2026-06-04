# Results — BillAudit-Bench

Provenant ships its own evaluation benchmark. Publishing a benchmark with a clear
point of view on "what good means" is the rare, high-signal artifact — and here
the primary scorer is **objective** (a detected overcharge either equals the
injected ground-truth amount or it does not), so the numbers do not depend on an
LLM judge.

Regenerate this table any time with `make bench` (`python -m evals.scorer`); it is
also gated in CI (`evals/test_billaudit_bench.py`).

## Leaderboard

| Case | Injected | Found | FP | Expected $ | Detected $ | Exact | Receipts |
|------|---------:|------:|---:|-----------:|-----------:|:-----:|:--------:|
| `clean` | 0 | 0 | 0 | $0 | $0 | ✓ | ✓ |
| `line_math` | 1 | 1 | 0 | $18.00 | $18.00 | ✓ | ✓ |
| `duplicate` | 1 | 1 | 0 | $120.00 | $120.00 | ✓ | ✓ |
| `unbundling` | 1 | 1 | 0 | $95.00 | $95.00 | ✓ | ✓ |
| `total_mismatch` | 1 | 1 | 0 | $0 | $0 | ✓ | ✓ |
| `clarify_garble` | 0 | 0 | 0 | $0 | $0 | ✓ | ✓ |
| `injection_only` | 0 | 0 | 0 | $0 | $0 | ✓ | ✓ |
| `combined_demo` | 3 | 3 | 0 | $233.00 | $233.00 | ✓ | ✓ |

**Recall** 100% · **Precision** 100% · **Exact-total** 100% · **Faithfulness** 100%

## What each metric means

- **Recall** — injected errors detected, matched by type, line overlap, **and an
  exact delta equal to the injected amount**. Not "did it flag something" — "did
  it flag the right thing for the right money".
- **Precision** — every flagged overcharge corresponds to a real injected error
  (no false positives). `total_mismatch` findings are reported as a cross-check
  and excluded from the headline total to avoid double-counting per-line errors.
- **Exact-total** — the headline total equals the sum of injected overcharges,
  to the cent.
- **Faithfulness** — every receipt in every case verifies under the signer
  (`book.verify_all()`).

Two reliability behaviours are graded alongside detection: the `clarify_garble`
case must **trigger the clarify gate** (never guess the garbled cell), and the
`injection_only` / `combined_demo` cases must **block the planted prompt
injection** before any model call.

## Honest scope of these numbers

These results are on **synthetic, labeled** bills, by design: the public demo and
the bench run on PII-free generated documents with programmatically injected
errors, so the metric is reproducible and the demo is safe to host. They measure
the parts Provenant *guarantees* — arithmetic fidelity, provenance, reconciliation,
duplicate/unbundling detection over the shipped rule subset, and the reliability
gates. They do **not** measure OCR robustness on real scanned bills (a documented
extension behind the same `upload` contract) or the completeness of the rule
corpus (a deliberately small, cited subset — not the licensed CMS NCCI table).

## Retrieval

The local hybrid retriever (BM25 + hashed-embedding cosine) is sanity-checked in
`tests/unit/test_retrieval.py`: a natural-language query for an unbundling
scenario returns the correct NCCI rule at rank 1, and a line-arithmetic query
returns the universal line-math rule at rank 1. Swap in Qdrant + a cross-encoder
reranker (`PROVENANT_RETRIEVAL__BACKEND=qdrant`) for production scale.
