# 03 · How it works · 工作原理

🔵 _For the curious. A little code, mostly ideas._ · _面向好奇的人。少量代码，主要讲思想。_

[English](#english) · [中文](#中文)

---

<a name="english"></a>

## English

The whole product reduces to one sentence: **the LLM is structurally forbidden
from producing a number, and any number that isn't backed by a cryptographic
receipt cannot be rendered as fact.** Here is how that is actually enforced.

### 1. The LLM may not do arithmetic

There is exactly **one** place in the system where a number can be born: a closed
registry of pure, audited formulas.

```python
# provenant/core/formulas.py — the ENTIRE arithmetic surface, reviewable at a glance
"line_total"   : qty * unit_price
"sum"          : sum(operands)         # reconcile a subtotal/total
"difference"   : minuend - subtrahend  # an overcharge delta
"percent_of"   : base * rate           # tax, coinsurance
...
```

There is no `eval`, no model-authored code, nothing to sandbox-escape. The LLM
cannot add two numbers; it can only *ask the engine to* and gets back a receipt.

### 2. Every number is born with a receipt

When the engine computes a figure, it emits an **HMAC-signed Proof Receipt** that
binds the inputs, where each came from, and the output:

```json
{
  "receipt_id": "6b495d3ceaad9161",
  "formula_id": "line_total",
  "formula_expr": "qty * unit_price",
  "inputs": [
    { "name": "qty",        "value": "2",     "source_span_id": "line:5:qty" },
    { "name": "unit_price", "value": "90.00", "source_span_id": "line:5:unit_price" }
  ],
  "output": "180.00",
  "signature": "7462973d46a892df5d4c1330dde19c85d4a120f01ea1f3b90f55a2756582ce1c"
}
```

The signature proves the math was *run* over *those exact inputs*. Tamper with any
field and the signature no longer verifies. (Money is always an exact `Decimal` —
floats are rejected at the boundary.)

### 3. The display contract: un-receipted ⇒ un-renderable

A figure can reach the user in exactly **two** shapes — never a raw number:

- `VerifiedFigure` — backed by a receipt that verifies → the green, click-to-open chip.
- `QuarantinedFigure` — everything else (no receipt, bad signature, or a claim that
  disagrees with its receipt) → the grey **"cannot verify"** chip.

Code that wants to show a number *must* route it through this contract. So "the
agent can't bluff a number past the boundary" is enforced by the type system, not
by good intentions. Even the dispute letter is fenced: the LLM never sees a dollar
figure, its prose is rejected if it contains *any* number, and a dispatch guard
blocks any money token in the letter not backed by a receipt.

### 4. The independent Verifier

A separate Verifier re-derives every verdict **from the receipts** (not from the
checks that produced them, and never via an LLM judge). It draws an honest line:

- **SUPPORTED** — proven arithmetic, book intact.
- **NEEDS_HUMAN** — the arithmetic is proven, but a *rule* judgment (e.g. "is this
  really unbundling?") is involved → surfaced for review, not asserted.
- **QUARANTINED** — anything unbacked, *and every finding* the moment the receipt
  book's integrity check fails.

### 5. The durable graph

The audit is a checkpointed state machine that pauses for a human twice (a
low-confidence **clarify** gate and a pre-dispatch **approval** gate) and survives
a crash:

```
ingest+guardrail → extract → [clarify ⏸] → audit → verify → draft → [approve ⏸] → export
        │                                                                      │
        └── pre-LLM injection + PII rails (OWASP LLM01/02)        idempotent, hash-chained
                                                                  audit ledger (no double-send)
```

Receipts are content-addressed under a **stable** signing key, so a receipt made
before a crash still verifies after a restart — and the dispatch effect is
idempotent, so resuming never sends the letter twice.

### Honest scope (important)

A receipt proves **arithmetic fidelity + provenance** — that the math was run over
the bound inputs. It does **not** prove the inputs were extracted correctly or that
the right rule was chosen; those are guarded separately (per-cell confidence + the
clarify gate; small, *cited*, versioned rule packs; the `NEEDS_HUMAN` verdict).
See [ADR-0002](../adr/0002-deterministic-compute-only.md) and
[ADR-0003](../adr/0003-proof-receipt-display-contract.md).

### Next

→ **[04 · Developer guide](04-developer-guide.md)** — the API, the MCP server, the eval bench.
Full diagram in [ARCHITECTURE.md](../ARCHITECTURE.md).

---

<a name="中文"></a>

## 中文

整个产品可以浓缩成一句话：**大模型在结构上被禁止产出数字；任何没有密码学收据背书的数字，都无法被当作事实渲染。** 下面是这句话到底如何被强制执行的。

### 1. 大模型不许做算术

系统里能"诞生"一个数字的地方**只有一个**：一个封闭的、经审计的纯函数公式表。

```python
# provenant/core/formulas.py —— 全部算术面，一屏可审
"line_total"   : qty * unit_price
"sum"          : sum(operands)         # 重算小计/总计
"difference"   : minuend - subtrahend  # 多收差额
"percent_of"   : base * rate           # 税、共付
...
```

没有 `eval`、没有模型生成的代码、没有沙箱可逃。大模型无法把两个数相加；它只能*请引擎去算*，拿回来的是一张收据。

### 2. 每个数字都带着收据诞生

引擎算出一个数时，会产出一张 **HMAC 签名的 Proof Receipt**，把输入、各自来源、输出绑定在一起：

```json
{
  "receipt_id": "6b495d3ceaad9161",
  "formula_id": "line_total",
  "formula_expr": "qty * unit_price",
  "inputs": [
    { "name": "qty",        "value": "2",     "source_span_id": "line:5:qty" },
    { "name": "unit_price", "value": "90.00", "source_span_id": "line:5:unit_price" }
  ],
  "output": "180.00",
  "signature": "7462973d46a892df5d4c1330dde19c85d4a120f01ea1f3b90f55a2756582ce1c"
}
```

签名证明算术是用*那几个确切输入*被*执行*过的。改动任何字段，签名都不再通过。（金额永远是精确的 `Decimal` —— 浮点数在边界处被拒绝。）

### 3. 展示契约：无收据 ⇒ 无法渲染

一个数字到达用户只有**两种**形态 —— 绝不会是裸数字：

- `VerifiedFigure` —— 有通过验证的收据背书 → 绿色、可点开的标签。
- `QuarantinedFigure` —— 其它一切（无收据、签名不对、或声称值与收据不符）→ 灰色**「无法验证」**标签。

想展示数字的代码*必须*走这个契约。所以"智能体无法把一个数字蒙混过边界"是由类型系统强制的，而非靠自觉。连争议信也被围栏：大模型永远看不到金额、它的散文若含*任何*数字就被作废、派发护栏会拦下信里任何无收据支撑的金额。

### 4. 独立校验器

一个独立的校验器**从收据**重新推导每个结论（不依赖产出它们的检查器，也绝不用 LLM 当裁判）。它划出一条诚实的线：

- **SUPPORTED** —— 算术已证明、账本完整。
- **NEEDS_HUMAN** —— 算术已证明，但牵涉*规则*判断（比如"这真的算拆分收费吗？"）→ 交人工复核，不下断言。
- **QUARANTINED** —— 任何无背书的；以及一旦账本完整性校验失败，**所有**发现。

### 5. 持久化图

审计是一个带检查点的状态机，会两次为人类暂停（低置信度的**澄清**闸门、派发前的**审批**闸门），并能从崩溃中恢复：

```
ingest+guardrail → extract → [澄清 ⏸] → audit → verify → draft → [审批 ⏸] → 导出
        │                                                                  │
        └── 预处理注入 + PII 护栏（OWASP LLM01/02）          幂等、哈希链审计账本（不重复派发）
```

收据在**稳定**签名密钥下按内容寻址，所以崩溃前生成的收据在重启后仍可验证 —— 而派发是幂等的，恢复时绝不会把信发两次。

### 诚实的能力边界（重要）

收据证明的是**算术忠实度 + 溯源** —— 算术是用绑定的输入执行的。它**不**代表输入抽取一定正确、或规则选对了；这些分别由"逐格置信度 + 澄清闸门""小而*带出处*的版本化规则包""`NEEDS_HUMAN` 裁决"守护。详见 [ADR-0002](../adr/0002-deterministic-compute-only.md) 和 [ADR-0003](../adr/0003-proof-receipt-display-contract.md)。

### 下一步

→ **[04 · 开发者指南](04-developer-guide.md)** —— API、MCP 服务、评测基准。完整数据流图见 [ARCHITECTURE.md](../ARCHITECTURE.md)。
