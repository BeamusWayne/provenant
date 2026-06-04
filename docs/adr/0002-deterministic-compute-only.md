# ADR-0002 — The LLM may not do arithmetic

[English](#english) · [中文](#中文)

<a name="english"></a>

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

---

<a name="中文"></a>

## 中文 · 大模型不许做算术

**背景。** 产品承诺是"每个数字可证明"。一个 LLM 即使吐出看起来对的金额，也无法给出证明，只能"听起来对"。对一个用来争议真金白银的工具，"听起来对"不够，"模型现在算术挺准"也不是保证。

**决策。** LLM 在**结构上被禁止产出一个数字**。所有算术走唯一一个口子：① 封闭的**公式表**（`core/formulas.py`）—— 纯 `Decimal` 函数的有限白名单，无 `eval`、无模型生成代码、无沙箱可逃，一屏可审。② **计算引擎**（`core/compute.py`）—— 把 `formula_id` 应用到带溯源的操作数，返回**签名 Proof Receipt**，而非裸数字。③ **展示契约**（ADR-0003）拒绝渲染任何无收据背书的数字。LLM 的唯一工作是*语言*。

**为什么用白名单而非代码沙箱。** 跑模型生成代码的沙箱是更*弱*的保证（你现在要防代码执行逃逸）。一个封闭的、审过的纯公式表**根本没有任意代码面** —— 操作集合有限可审。这既更安全也更好论证。

**诚实边界。** 收据证明的是**绑定输入上的算术忠实执行**，*不*证明输入抽取正确、或选对了公式/规则。那些分别由"逐格置信度 + 澄清闸门""小而带出处的版本化规则包""校验器的 `NEEDS_HUMAN` 裁决"守护。详见 ADR-0003。

**后果。** 金额处处是 `Decimal`，浮点在边界被拒；加一个计算 = 加一个审过的公式，而非调 prompt；保证是可校验的（"这个数对不对"是可判定的），所以评测门禁能用客观打分器而非 LLM 裁判。
