# Architecture · 架构

[English](#english) · [中文](#中文)

<a name="english"></a>

Provenant is a durable, checkpointed audit graph wrapped in a glass-box cockpit.
The spine is the **trust kernel** — the only place a number can be born, always
paired with a signed receipt — and everything else is arranged so that no
un-receipted number can reach the user.

## Data flow

```
                         ┌───────────────────────── cockpit (React 19) ─────────────────────────┐
                         │  split-pane bill · streaming plan · click-to-verify Proof Receipt     │
                         │  cards · quarantine chips · clarify & approval gates · cost meter      │
                         └───────────────▲───────────────────────────────────────────────────────┘
                                  SSE events │ REST (start / clarify / approve / receipt)
┌──────────────────────────────────────────┴────────────────────────────────────────────────────┐
│ FastAPI  ──  view serialization applies the display contract (money = exact strings on the wire)│
└──────────────────────────────────────────┬────────────────────────────────────────────────────┘
                                            │
                        ┌───────────────────▼─────────────────────┐
                        │  AuditGraph (durable, checkpointed)      │   ← SQLite checkpointer
                        │                                          │   ← per-session budget
                        │  ingest+guardrail → extract → [clarify⏸] │   ← append-only hash-chained
                        │     → audit → verify → draft → [approve⏸]│      audit ledger (idempotent)
                        │     → finalize (export, idempotent)      │
                        └───┬─────────┬──────────┬─────────┬───────┘
                            │         │          │         │
            pre-LLM rails ──┘         │          │         └── LLM gateway (model-agnostic)
        injection (LLM01) +          │          │              replay (offline) | LiteLLM
        PII scrub (LLM02)            │          │              budget kill-switch (LLM10)
                                     │          │
                   rule packs ───────┘          └────── Verifier (independent)
              universal + medical_ncci                  verdicts re-derived from receipts
              (pluggable, versioned, cited)             SUPPORTED / NEEDS_HUMAN / QUARANTINED
                                     │
                       ┌─────────────▼──────────────── trust kernel ───────────────┐
                       │  compute engine → HMAC-signed Proof Receipts               │
                       │  closed formula whitelist (LLM cannot do arithmetic)       │
                       │  display contract: un-receipted figure → quarantine        │
                       └────────────────────────────────────────────────────────────┘
```

## Components (by package)

| Package | Responsibility |
|---|---|
| `core` | The trust kernel: exact money, signed Proof Receipts, the formula whitelist, the compute engine, the display contract, the hash-chained audit ledger. Pure, no heavy deps. |
| `domain` | Typed `CaseFile`/`Cell` (per-cell confidence + provenance) and receipt-backed `Finding`s. |
| `rules` | Pluggable `RulePack` protocol + registry; `universal` (arithmetic) and `medical_ncci` (unbundling) packs; the deterministic `run_audit` runner. |
| `extract` | Upload → typed `CaseFile`; synthetic PII-free bill generator (demo + bench substrate). |
| `retrieval` | Local hybrid BM25 + hashed-embedding retriever over the rule corpus (Qdrant-swappable). |
| `llm` | Model-agnostic gateway, offline replay provider, per-session budget, fenced agent ops (drafting). |
| `guardrails` | Pre-LLM injection + PII rails; post-LLM dispatch validation. Each tagged to an OWASP LLM-Top-10 id. |
| `verify` | The independent Verifier — verdicts re-derived from receipts, not LLM-judged. |
| `graph` | Serializable `AuditState`, checkpointer, nodes, and the durable orchestrator. |
| `obs` | OpenTelemetry GenAI spans + the numeric-faithfulness regression alert. |
| `api` | FastAPI app, SSE streaming, view serialization. |
| `mcp` | MCP server exposing the audit tools to other agents. |
| `runtime` | Composition root: stable signing key, shared engine/ledger/checkpointer, per-session graphs. |

## The two human-in-the-loop gates

1. **Clarify** — extraction yields a low-confidence cell (e.g. a garbled `qty`).
   The graph pauses (`interrupt`) and asks rather than guessing. Resume applies
   the correction and re-extracts.
2. **Approval** — before any dispatch, the graph pauses with the drafted letter.
   Nothing leaves without sign-off; "dispatch" is export-only (no auto-send).

## Durability

`AuditState` is checkpointed after every node. Receipts are content-addressed
under a **stable** signing key, so a receipt created before a crash still verifies
after a restart. The audit ledger is append-only, hash-chained, and idempotent:
resuming after a crash re-derives deterministically and **never dispatches twice**.

## Request lifecycle (HTTP)

```
POST /api/audits/start        → run to first interrupt → { thread_id, status }
GET  /api/audits/:id/stream   → SSE: timeline events unfold, then full state
POST /api/audits/:id/clarify  → resume past the clarify gate
POST /api/audits/:id/approve  → resume past the approval gate (export)
GET  /api/audits/:id/receipts/:rid → the Proof Receipt behind a figure
```

---

<a name="中文"></a>

## 中文

Provenant 是一个**持久化、带检查点的审计图**，外面包着一个**玻璃盒驾驶舱**。它的脊梁是**信任内核** —— 系统里唯一能"诞生"数字的地方，且数字永远与一张签名收据成对出现；其余一切都被安排成：**任何未带收据的数字都无法到达用户**。数据流图见上方英文部分的 *Data flow*。

### 各组件职责（按包）

| 包 | 职责 |
|---|---|
| `core` | 信任内核：精确金额、签名 Proof Receipt、公式白名单、计算引擎、展示契约、哈希链审计账本。纯 Python、无重依赖，是全系统最需要正确的部分。 |
| `domain` | 带逐格置信度与溯源的 `CaseFile`/`Cell`；收据背书的 `Finding`。 |
| `rules` | 可插拔 `RulePack` 协议 + 注册表；`universal`（算术）与 `medical_ncci`（拆分收费）包；确定性 `run_audit` 运行器。 |
| `extract` | 上传 → 类型化 `CaseFile`；合成、无 PII 账单生成器（演示 + 评测的底座）。 |
| `retrieval` | 规则语料上的本地混合检索（BM25 + 哈希嵌入；可换 Qdrant）。 |
| `llm` | 模型无关网关、离线 replay 提供方、每会话预算、被围栏的智能体操作（起草）。 |
| `guardrails` | 预处理注入 + PII 护栏；后处理派发校验。每条都标注 OWASP LLM Top-10 编号。 |
| `verify` | 独立校验器 —— 结论从收据重新推导，不用 LLM 当裁判。 |
| `graph` | 可序列化 `AuditState`、检查点存储、节点、持久化编排器。 |
| `obs` | OpenTelemetry GenAI spans + 数值忠实度回归告警。 |
| `api` | FastAPI、SSE、视图序列化。 |
| `mcp` | 对外暴露审计工具的 MCP 服务。 |
| `runtime` | 组装根：稳定签名密钥、共享引擎/账本/检查点、每会话预算。 |

### 两道人在回路闸门

1. **澄清** —— 抽取时遇到低置信度单元格（如被识别坏的 `qty`），图会 `interrupt` 暂停并询问，而不是猜测。恢复时应用更正并重新抽取。
2. **审批** —— 任何派发之前，图会带着起草好的信暂停。未经批准什么都不发；"派发"只是导出（绝不自动发送）。

### 持久性

每个节点之后都会对 `AuditState` 做检查点。收据在**稳定**签名密钥下按内容寻址，所以崩溃前生成的收据在重启后仍可验证；审计账本是追加式、哈希链、幂等的：崩溃后恢复会确定性地重新推导，且**绝不重复派发**。

### 请求生命周期（HTTP）

接口同上方英文 *Request lifecycle*：`start`（跑到首个中断）→ `stream`（SSE 推送时间线再推完整状态）→ `clarify` / `approve`（越过两道闸门）→ `receipts/:rid`（取某个金额背后的 Proof Receipt）。
