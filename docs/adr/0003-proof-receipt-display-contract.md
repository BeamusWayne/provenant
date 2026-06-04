# ADR-0003 — The Proof-Receipt display contract (and its honest scope)

[English](#english) · [中文](#中文)

<a name="english"></a>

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

---

<a name="中文"></a>

## 中文 · Proof-Receipt 展示契约（及其诚实边界）

**背景。** ADR-0002 让每个 Provenant 推导的数字都成签名收据。但一个保证再强，也只看它最弱的出口：只要还有某条代码路径能把裸数字推给 UI，承诺就漏了。这个边界必须由**构造**强制，而非靠自觉。

**决策。** 一个数字到达用户**恰好两种形态**（`core/display_contract.py`）：

- `VerifiedFigure` —— 有在我方签名器下通过验证、且输出等于该数字的收据；带 `receipt_id`，供 UI 打开 Proof Receipt 卡片。
- `QuarantinedFigure` —— *其它一切*（无收据、签名不过、或声称值与收据不符）：渲染成灰色"无法验证"标签 + 原因，**绝不作为自信的事实**。

没有第三种形态、没有裸 `Decimal` 形态。想展示数字的代码必须走 `present()` / `present_claim()`。对抗路径 `present_claim` 专门抓"模型想声称一个它无法支撑的数字"—— 任何不符都被隔离。

**诚实边界（承重的告诫）。** 一个 verified 数字证明的是**算术忠实度 + 溯源**。它*不*证明：某个输入单元格被 OCR/抽取正确（由逐格置信度 + 澄清闸门守护 —— 低置信度单元格绝不猜测）；或选对了规则（由小而**带出处**的版本化规则包、以及校验器对规则依赖型发现的 `NEEDS_HUMAN` 裁决守护）。这一点在 README 和 UI 中大声标注，输出框定为"供专业人士复核的证据"，且未经人工批准什么都不发。签名哈希是忠实度与溯源的保证，不是对领域无所不知的声称。

**后果。** 校验器和 UI 无法被骗去把一个无背书数字当事实展示，最坏情况是诚实的"无法验证"；"诚实失败"（一个可见的隔离）被当作特性而非 bug —— 正是它让那些 verified 的数字可信。
