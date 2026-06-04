# Results — BillAudit-Bench · 评测结果

[English](#english) · [中文](#中文)

<a name="english"></a>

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

---

<a name="中文"></a>

## 中文

Provenant 自带评测基准。**发布一个有明确"什么算好"观点的基准**，是稀有且高信号的产物 —— 而这里的主打分器是**客观的**（一个检出的多收要么完全等于注入的标准答案，要么不等），所以分数不依赖 LLM 裁判。

随时用 `make bench`（`python -m evals.scorer`）重新生成上方榜单；CI 也用 `evals/test_billaudit_bench.py` 把它设为门禁。

> **召回 100% · 精确率 100% · 总额精确 100% · 忠实度 100%**

### 各指标含义

- **召回（Recall）** —— 被检出的注入错误，按**类型 + 行重叠 + 金额完全相等**匹配。不是"有没有报点什么"，而是"对的事、对的金额"。
- **精确率（Precision）** —— 每个被标的多收都对应一个真实注入错误（无误报）。`total_mismatch` 作为交叉校验报告，并从头条总额中排除以避免重复计数。
- **总额精确（Exact-total）** —— 头条总额精确到分等于注入多收之和。
- **忠实度（Faithfulness）** —— 每个用例里每张收据都通过签名验证（`book.verify_all()`）。

还有两个可靠性行为一并被打分：`clarify_garble` 必须**触发澄清闸门**（绝不猜测被识别坏的单元格），`injection_only` / `combined_demo` 必须在任何模型调用前**拦下植入的提示词注入**。

### 这些数字的诚实边界

这些结果跑在**合成、有标注**的账单上，是有意为之：公开演示与评测都用程序化注入错误的无 PII 合成单据，所以指标可复现、演示可安全托管。它们衡量的是 Provenant *保证*的部分 —— 算术忠实度、溯源、对账、所发布规则子集上的重复/拆分检测、以及可靠性闸门。它们**不**衡量真实扫描件上的 OCR 鲁棒性（同一 `upload` 契约下的文档化扩展），也不衡量规则语料的完整性（有意做小、带出处的子集 —— 非 CMS NCCI 正式授权表）。

### 检索

本地混合检索（BM25 + 哈希嵌入余弦）在 `tests/unit/test_retrieval.py` 中做了健全性检查：一个关于拆分收费的自然语言查询在第 1 位返回正确的 NCCI 规则，一个关于行算术的查询在第 1 位返回通用 line-math 规则。生产规模可换 Qdrant + cross-encoder 重排（`PROVENANT_RETRIEVAL__BACKEND=qdrant`）。
