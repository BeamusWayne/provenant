# 05 · Extending Provenant · 扩展

🔵 _For developers building on it._ · _面向在它之上构建的程序员。_

[English](#english) · [中文](#中文)

---

<a name="english"></a>

## English

### Add a rule pack (a new vertical)

A **rule pack** is a package under `provenant.rules` that exposes `load()`. Adding
a vertical (telecom, hotel folio, paystub…) is **adding a package and a name** —
the core never changes. Here's a complete, working example pack that flags
unusually large single-line charges for review.

**`src/provenant/rules/highvalue/checks.py`** — the detector:

```python
from decimal import Decimal

from provenant.core.compute import Operand
from provenant.domain.findings import Finding
from provenant.rules.base import AuditContext, CheckOutput

_THRESHOLD = Decimal("1000")


class HighValueLineCheck:
    id = "highvalue.large_line"
    finding_type = "quantity_anomaly"

    def run(self, ctx: AuditContext) -> CheckOutput:
        findings, receipts = [], []
        for li in ctx.casefile.line_items:
            if li.amount.value is None or li.amount.value <= _THRESHOLD:
                continue
            # Receipt-back the amount we surface, like any other figure.
            amt = ctx.engine.compute(
                "sum", [Operand("amount", li.amount.value, source_span_id=li.amount.span.span_id)]
            )
            receipts.append(amt.receipt)
            findings.append(
                Finding(
                    finding_id=f"highvalue-{li.line_id}",
                    type="quantity_anomaly",
                    severity="warning",
                    title=f"Line {li.line_id}: unusually large charge",
                    explanation=f"{li.description!r} is charged {li.amount.value}, above review threshold.",
                    line_ids=(li.line_id,),
                    claimed_value=li.amount.value,
                    claimed_span_id=li.amount.span.span_id,
                    delta_receipt_id=amt.receipt_id,
                )
            )
        return CheckOutput(tuple(findings), tuple(receipts))
```

**`src/provenant/rules/highvalue/__init__.py`** — the pack + its citable corpus:

```python
from provenant.rules.base import Rule, RulePack
from provenant.rules.highvalue.checks import HighValueLineCheck

_V = "2026.06.0"
_RULES = (
    Rule(rule_id="highvalue.large_line", pack="highvalue", pack_version=_V,
         title="Large single-line charges warrant review",
         source="Provenant example pack",
         text="A single line above the review threshold should be double-checked.",
         keywords=("large", "review", "threshold")),
)


class HighValuePack:
    name = "highvalue"
    version = _V
    def rules(self): return _RULES
    def checks(self): return (HighValueLineCheck(),)


def load() -> RulePack:
    return HighValuePack()
```

Activate it — no core change:

```bash
export PROVENANT_RULES__PACKS=universal,medical_ncci,highvalue
make demo
```

The check produces a `quantity_anomaly` finding. Because that type isn't in the
"overcharge" set, it's reported as a **review flag** (the Verifier marks it
`NEEDS_HUMAN`), not added to the headline total — exactly the honest behaviour you
want for a judgment call. Add a test in `tests/` and you're done.

> The fully-typed version of this pack (passing `mypy --strict`) ships in the repo
> at `src/provenant/rules/highvalue/` — so this example is real, not pseudocode.

### Swap the LLM (model-agnostic)

The default is the offline replay stub. To use a real model:

```bash
uv sync --extra llm
export PROVENANT_LLM__MODEL=anthropic/claude-sonnet-4-6   # or openai/gpt-4o, qwen/…, ollama/…
export ANTHROPIC_API_KEY=sk-ant-…
export PROVENANT_LLM__SESSION_BUDGET_USD=0.50             # hard per-session ceiling
make demo
```

Everything else is identical — the gateway, the forward-looking budget kill-switch,
the OTel spans, and (crucially) the number-fence on the LLM's prose all apply
unchanged. The model still only writes language.

### Optional extras

The core install is light and runs everything offline. Turn on production
back-ends as needed:

```bash
uv sync --extra langgraph    # lift the graph nodes into a LangGraph StateGraph (ADR-0001)
uv sync --extra qdrant       # Qdrant hybrid retrieval instead of the local one
uv sync --extra guardrails   # Microsoft Presidio for NER-grade PII detection
uv sync --extra obs          # Langfuse / OTLP span export
uv sync --extra mcp          # the MCP server
uv sync --extra postgres     # Postgres checkpointer/ledger
```

### Deploy notes

- **Stable signing key.** Set `PROVENANT_RECEIPTS__SIGNING_KEY` (generate with
  `python -m provenant.core.receipts keygen`) so receipts verify across restarts
  and replicas. Without it, an ephemeral key is persisted under `data/runtime/`.
- **Durable storage.** Point `PROVENANT_DB__URL` at Postgres for the checkpointer.
- **Observability.** `PROVENANT_OBS__EXPORTER=otlp` (or `langfuse`) to ship the
  GenAI spans and the numeric-faithfulness regression alert.
- **The full stack.** `docker compose --profile full up --build` adds Qdrant.
  CI builds both images and runs lint + `mypy --strict` + tests + the eval gate.

### That's the tour

You can now run it, understand it, drive it, and extend it. Back to the
[index](README.md) · the [main README](../../README.md) · the [ADRs](../adr).

---

<a name="中文"></a>

## 中文

### 加一个规则包（新垂直领域）

**规则包**就是 `provenant.rules` 下一个暴露 `load()` 的包。加一个垂直领域（电信、酒店账单、工资单…）就是**加一个包 + 一个名字** —— 核心不动。下面是一个完整、可运行的示例包，用于把异常大额的单行收费标记出来复核。

**`src/provenant/rules/highvalue/checks.py`** —— 检测器：

```python
from decimal import Decimal

from provenant.core.compute import Operand
from provenant.domain.findings import Finding
from provenant.rules.base import AuditContext, CheckOutput

_THRESHOLD = Decimal("1000")


class HighValueLineCheck:
    id = "highvalue.large_line"
    finding_type = "quantity_anomaly"

    def run(self, ctx: AuditContext) -> CheckOutput:
        findings, receipts = [], []
        for li in ctx.casefile.line_items:
            if li.amount.value is None or li.amount.value <= _THRESHOLD:
                continue
            # 像任何其它数字一样，给要展示的金额配一张收据。
            amt = ctx.engine.compute(
                "sum", [Operand("amount", li.amount.value, source_span_id=li.amount.span.span_id)]
            )
            receipts.append(amt.receipt)
            findings.append(
                Finding(
                    finding_id=f"highvalue-{li.line_id}",
                    type="quantity_anomaly",
                    severity="warning",
                    title=f"第 {li.line_id} 行：异常大额收费",
                    explanation=f"{li.description!r} 收取 {li.amount.value}，高于复核阈值。",
                    line_ids=(li.line_id,),
                    claimed_value=li.amount.value,
                    claimed_span_id=li.amount.span.span_id,
                    delta_receipt_id=amt.receipt_id,
                )
            )
        return CheckOutput(tuple(findings), tuple(receipts))
```

**`src/provenant/rules/highvalue/__init__.py`** —— 包 + 可引用的语料：

```python
from provenant.rules.base import Rule, RulePack
from provenant.rules.highvalue.checks import HighValueLineCheck

_V = "2026.06.0"
_RULES = (
    Rule(rule_id="highvalue.large_line", pack="highvalue", pack_version=_V,
         title="大额单行收费值得复核",
         source="Provenant 示例包",
         text="超过复核阈值的单行应被再次核对。",
         keywords=("large", "review", "threshold")),
)


class HighValuePack:
    name = "highvalue"
    version = _V
    def rules(self): return _RULES
    def checks(self): return (HighValueLineCheck(),)


def load() -> RulePack:
    return HighValuePack()
```

启用它 —— 核心零改动：

```bash
export PROVENANT_RULES__PACKS=universal,medical_ncci,highvalue
make demo
```

这个检查产出 `quantity_anomaly` 发现。因为该类型不在"多收"集合里，它会作为**复核标记**报告（校验器标 `NEEDS_HUMAN`），不计入头条总额 —— 这正是一个需要判断的事项应有的诚实行为。在 `tests/` 里加个测试就完成了。

> 这个包的完整带类型版本（通过 `mypy --strict`）已随仓库发布在 `src/provenant/rules/highvalue/` —— 所以这个示例是真的，不是伪代码。

### 换大模型（模型无关）

默认是离线 replay stub。要用真实模型：

```bash
uv sync --extra llm
export PROVENANT_LLM__MODEL=anthropic/claude-sonnet-4-6   # 或 openai/gpt-4o、qwen/…、ollama/…
export ANTHROPIC_API_KEY=sk-ant-…
export PROVENANT_LLM__SESSION_BUDGET_USD=0.50             # 每会话硬上限
make demo
```

其它一切完全一致 —— 网关、前瞻式预算熔断、OTel spans、以及（关键的）对 LLM 散文的数字围栏都原样生效。模型依然只负责措辞。

### 可选 extras

核心安装很轻、全程离线即可运行。按需开启生产后端：

```bash
uv sync --extra langgraph    # 把图节点抬进 LangGraph StateGraph（ADR-0001）
uv sync --extra qdrant       # 用 Qdrant 混合检索替代本地检索
uv sync --extra guardrails   # 用微软 Presidio 做 NER 级 PII 检测
uv sync --extra obs          # Langfuse / OTLP span 导出
uv sync --extra mcp          # MCP 服务
uv sync --extra postgres     # Postgres 检查点/账本
```

### 部署要点

- **稳定签名密钥。** 设 `PROVENANT_RECEIPTS__SIGNING_KEY`（用 `python -m provenant.core.receipts keygen` 生成），让收据在重启和多副本间都可验证。不设的话会在 `data/runtime/` 下持久化一个临时密钥。
- **持久化存储。** 把 `PROVENANT_DB__URL` 指向 Postgres 作为检查点存储。
- **可观测。** `PROVENANT_OBS__EXPORTER=otlp`（或 `langfuse`）以导出 GenAI spans 和数值忠实度回归告警。
- **完整栈。** `docker compose --profile full up --build` 会加上 Qdrant。CI 会构建两个镜像并跑 lint + `mypy --strict` + 测试 + 评测门禁。

### 教程到此结束

现在你能跑它、懂它、驱动它、扩展它了。回到[索引](README.md) · [主 README](../../README.md) · [ADRs](../adr)。
