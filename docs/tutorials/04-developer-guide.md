# 04 · Developer guide · 开发者指南

🔵 _For developers. Real commands, real output._ · _面向程序员。真实命令、真实输出。_

[English](#english) · [中文](#中文)

---

<a name="english"></a>

## English

### Setup

```bash
make install     # uv sync (backend) + npm install (cockpit)
make check       # ruff + mypy --strict + pytest  (the quality gate)
make api         # serve the API on :8000
```

Everything below runs **offline** against the deterministic replay model — no API
key needed. The package layout is in the [main README](../../README.md#project-layout).

### The REST API

Start an audit (the demo bill), then read its state:

```bash
# 1. start — runs to the first interrupt, returns a thread id
curl -s localhost:8000/api/audits/start -H 'content-type: application/json' \
     -d '{"use_demo": true}'
# → {"thread_id":"ab12…","case_id":"case-…","status":"awaiting_approval"}

# 2. fetch the full audit view (findings, figures, timeline, cost, pending gate)
curl -s localhost:8000/api/audits/<thread_id> | jq '.total_overcharge'
# → { "status":"verified", "display":"$233.00", "value":"233.00", "receipt_id":"…" }

# 3. open the Proof Receipt behind any figure
curl -s localhost:8000/api/audits/<thread_id>/receipts/<receipt_id> | jq '.verified, .output'
# → true  "233.00"

# 4. approve (export) or decline — resumes past the approval gate
curl -s localhost:8000/api/audits/<thread_id>/approve -H 'content-type: application/json' \
     -d '{"approved": true}'
# → {"status":"completed", ...}
```

The cockpit also streams the plan live over **SSE** at
`GET /api/audits/<thread_id>/stream`. Money always crosses the wire as a **string**
(never a float), and every figure arrives `verified` (with a `receipt_id`) or
`quarantined` (with a `reason`) — the display contract, enforced at the API boundary.

### The MCP server

Other agents can use Provenant as **verifiable context** via MCP — five tools:
`extract_lineitems`, `fetch_rule`, `recompute`, `verify_receipt`, `audit_bill`.

```bash
uv sync --extra mcp        # install the MCP extra
provenant-mcp              # run the stdio server
```

`fetch_rule("unbundling metabolic panel")` returns cited, ranked rules:

```json
[
  {
    "rule_id": "ncci.80053.80048",
    "pack": "medical_ncci",
    "title": "NCCI PTP edit 80053/80048: Basic metabolic panel bundled into Comprehensive metabolic panel",
    "source": "CMS NCCI PTP edits (illustrative subset — not the licensed table)",
    "score": 0.8556
  }
]
```

`audit_bill(upload)` runs the whole pipeline and returns receipt-backed findings:

```json
{
  "findings": [
    { "type": "line_math_error", "overcharge": "$18.00",  "receipt_id": "68f4325f…" },
    { "type": "duplicate_charge","overcharge": "$120.00", "receipt_id": "50affa2f…" },
    { "type": "unbundling_violation", "overcharge": "$95.00", "citation": "NCCI PTP edit 80053/80048" }
  ],
  "total_overcharge": "$233.00",
  "book_intact": true
}
```

The calling model is told, in the server instructions, to **call `recompute`
instead of doing arithmetic** and to cite the receipt id — Provenant's discipline,
exported to whatever agent consumes it.

### The eval bench (BillAudit-Bench)

Provenant ships its own benchmark of labeled synthetic bills with injected,
ground-truthed errors. The primary scorer is **objective** (no LLM judge):

```bash
make bench        # prints the leaderboard
uv run pytest evals    # the CI gate
```

```text
| Case            | Injected | Found | FP | Expected $ | Detected $ | Exact | Receipts |
| `combined_demo` |        3 |     3 |  0 |    $233.00 |    $233.00 |   ✓   |    ✓     |
…
Recall 100% · Precision 100% · Exact-total 100% · Faithfulness 100%
```

"Found" matches by **type + line overlap + exact delta** — not "did it flag
something" but "the right thing for the right money." See [RESULTS.md](../RESULTS.md).

### How offline replay works

The whole stack runs with no API key because the default LLM provider is a
deterministic **replay** stub (`provenant/llm/stub.py`) that returns fixed,
number-free prose. The LLM only ever writes language; the numbers are deterministic
and reproducible, so CI and the public demo are byte-identical and free. Point
`PROVENANT_LLM__MODEL` at a real model to go live — the gateway, budget kill-switch,
and observability are identical either way.

### Next

→ **[05 · Extending Provenant](05-extending.md)** — add a rule pack, swap the model, deploy.

---

<a name="中文"></a>

## 中文

### 准备

```bash
make install     # uv sync（后端）+ npm install（驾驶舱）
make check       # ruff + mypy --strict + pytest（质量门禁）
make api         # 在 :8000 启动 API
```

下面一切都**离线**跑在确定性 replay 模型上 —— 无需 API Key。包结构见 [主 README](../../README.md#project-layout)。

### REST API

启动一次审计（演示账单），再读取状态：

```bash
# 1. start —— 跑到第一个中断，返回 thread id
curl -s localhost:8000/api/audits/start -H 'content-type: application/json' \
     -d '{"use_demo": true}'
# → {"thread_id":"ab12…","status":"awaiting_approval"}

# 2. 取完整审计视图（发现、金额、时间线、成本、待办闸门）
curl -s localhost:8000/api/audits/<thread_id> | jq '.total_overcharge'
# → { "status":"verified", "display":"$233.00", "receipt_id":"…" }

# 3. 打开任意金额背后的证明收据
curl -s localhost:8000/api/audits/<thread_id>/receipts/<receipt_id> | jq '.verified, .output'
# → true  "233.00"

# 4. 批准（导出）或拒绝 —— 越过审批闸门继续
curl -s localhost:8000/api/audits/<thread_id>/approve -H 'content-type: application/json' \
     -d '{"approved": true}'
```

驾驶舱还通过 **SSE** 在 `GET /api/audits/<thread_id>/stream` 实时推送计划。金额永远以**字符串**过线（绝非浮点），每个数字到达时要么 `verified`（带 `receipt_id`）、要么 `quarantined`（带 `reason`）—— 展示契约在 API 边界处强制执行。

### MCP 服务

其它智能体可以通过 MCP 把 Provenant 当作**可验证的上下文** —— 五个工具：`extract_lineitems`、`fetch_rule`、`recompute`、`verify_receipt`、`audit_bill`。

```bash
uv sync --extra mcp        # 安装 mcp extra
provenant-mcp              # 运行 stdio 服务
```

`fetch_rule("unbundling metabolic panel")` 返回带出处、按相关度排序的规则：

```json
[
  {
    "rule_id": "ncci.80053.80048",
    "pack": "medical_ncci",
    "title": "NCCI PTP edit 80053/80048: Basic metabolic panel bundled into Comprehensive metabolic panel",
    "source": "CMS NCCI PTP edits (illustrative subset — not the licensed table)",
    "score": 0.8556
  }
]
```

`audit_bill(upload)` 跑完整流水线，返回收据背书的发现：

```json
{
  "findings": [
    { "type": "line_math_error", "overcharge": "$18.00",  "receipt_id": "68f4325f…" },
    { "type": "duplicate_charge","overcharge": "$120.00", "receipt_id": "50affa2f…" },
    { "type": "unbundling_violation", "overcharge": "$95.00", "citation": "NCCI PTP edit 80053/80048" }
  ],
  "total_overcharge": "$233.00",
  "book_intact": true
}
```

服务的 instructions 会明确告诉调用模型：**用 `recompute` 而不是自己算**，并引用收据 id —— 把 Provenant 的纪律导出给任何消费它的智能体。

### 评测基准（BillAudit-Bench）

Provenant 自带一套带标注的合成账单基准，错误是程序化注入、有标准答案。主打分器是**客观的**（无 LLM 裁判）：

```bash
make bench        # 打印榜单
uv run pytest evals    # CI 门禁
```

```text
| 用例            | 注入 | 检出 | 误报 | 应得 $ | 检出 $ | 精确 | 收据 |
| `combined_demo` |   3 |   3 |   0 | $233.00 | $233.00 | ✓ | ✓ |
…
召回 100% · 精确率 100% · 总额精确 100% · 忠实度 100%
```

"检出"按 **类型 + 行重叠 + 金额完全相等** 匹配 —— 不是"有没有报点什么"，而是"对的事、对的金额"。详见 [RESULTS.md](../RESULTS.md)。

### 离线 replay 如何工作

整套栈无需 API Key，因为默认 LLM 提供方是一个确定性的 **replay** stub（`provenant/llm/stub.py`），返回固定、无数字的散文。大模型只负责措辞；数字是确定且可复现的，所以 CI 和公开演示逐字节一致且免费。把 `PROVENANT_LLM__MODEL` 指向真实模型即可上线 —— 网关、预算熔断、可观测在两种模式下完全一致。

### 下一步

→ **[05 · 扩展 Provenant](05-extending.md)** —— 加规则包、换模型、部署。
