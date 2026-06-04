// All user-facing strings, EN + 中文. Dynamic content (timeline, findings,
// clarify) is localized from the *structured* fields the backend sends — codes,
// kinds, amounts — not from its English free text, so switching is instant and
// consistent. Source-document text (e.g. a line's description) is intentionally
// left as-is: you do not translate the bill itself.

import type { Lang } from "./i18n";
import type { ClarifyRequest, Finding, Letter, TimelineEvent } from "../types";

type Pair = { en: string; zh: string };

export const UI: Record<string, Pair> = {
  // header / brand
  brand_tag: {
    en: "prove every number — the agent that refuses to bluff",
    zh: "为每一个数字给出证明 —— 不糊弄的审计 Agent",
  },
  lang_label: { en: "EN", zh: "中" },

  // landing
  landing_title: {
    en: "This bill feels wrong. Let’s prove it.",
    zh: "这张账单感觉不对劲。我们来证明它。",
  },
  landing_sub: {
    en: "Provenant re-derives every line from your documents and the billing rules, and shows each figure as a click-to-verify Proof Receipt. The model is forbidden from doing arithmetic — any number it can’t back is shown as “cannot verify”, never as fact.",
    zh: "Provenant 依据你的单据与计费规则重新推导每一行金额，并把每个数字渲染成「可点击验证的证明收据」。大模型被禁止做任何算术 —— 凡是它无法支撑的数字，一律显示「无法验证」，绝不冒充事实。",
  },
  beat_injection: {
    en: "A planted prompt-injection in the bill is blocked on screen",
    zh: "账单里植入的提示词注入会被当场拦截",
  },
  beat_overcharge: {
    en: "Duplicate & unbundling overcharges, each with a signed receipt",
    zh: "重复收费与拆分收费，每一笔都带签名收据",
  },
  beat_approval: { en: "Nothing is sent without your approval", zh: "未经你批准，不会发送任何东西" },
  cta: { en: "Audit the demo bill →", zh: "审计演示账单 →" },
  cta_loading: { en: "Loading…", zh: "加载中…" },
  cta_upload: { en: "Upload your bill (.json)", zh: "上传你的账单（.json）" },
  cta_or: { en: "or", zh: "或" },
  template_download: { en: "Download the demo as a template", zh: "下载演示账单作为模板" },
  landing_meta: { en: "synthetic bill · {n} lines · PII-free", zh: "合成账单 · {n} 行 · 无隐私数据" },

  // cost meter
  cost: { en: "cost", zh: "成本" },
  cost_title: { en: "{calls} model calls · {tokens} tokens", zh: "{calls} 次模型调用 · {tokens} tokens" },

  // bill pane
  bill_extracting: { en: "Extracting bill…", zh: "正在抽取账单…" },
  bill_lines: { en: "{n} lines", zh: "{n} 行" },
  col_num: { en: "#", zh: "序号" },
  col_code: { en: "Code", zh: "代码" },
  col_desc: { en: "Description", zh: "项目" },
  col_qty: { en: "Qty", zh: "数量" },
  col_unit: { en: "Unit", zh: "单价" },
  col_amount: { en: "Amount", zh: "金额" },
  col_total: { en: "Total", zh: "合计" },
  cell_low_title: { en: "low-confidence extraction", zh: "低置信度抽取" },

  // figures / chips
  chip_cannot_verify: { en: "cannot verify", zh: "无法验证" },
  chip_proof: { en: "✓ proof", zh: "✓ 证明" },
  chip_verify_hint: {
    en: "Click to verify — open the Proof Receipt",
    zh: "点击验证 —— 打开证明收据",
  },
  fig_billed: { en: "billed", zh: "账单金额" },
  fig_correct: { en: "correct", zh: "正确金额" },
  fig_overcharge: { en: "overcharge", zh: "多收" },

  // verify summary
  v_proven: { en: "{n} proven", zh: "{n} 已证明" },
  v_review: { en: "{n} need review", zh: "{n} 待复核" },
  v_quar: { en: "{n} quarantined", zh: "{n} 已隔离" },
  ledger: { en: "ledger", zh: "账本" },
  ledger_intact: { en: "intact", zh: "完整" },
  ledger_broken: { en: "BROKEN", zh: "已损坏" },

  // total card
  total_label: { en: "Total provable overcharge", zh: "可证明的多收总额" },
  total_label_quar: { en: "Total overcharge", zh: "多收总额" },
  total_click: { en: "✓ click to verify", zh: "✓ 点击验证" },
  no_findings: { en: "No overcharges found on this bill.", zh: "这张账单未发现多收。" },

  // banners
  completed_banner: {
    en: "Audit complete. Every dollar you saw is click-provable.",
    zh: "审计完成。你看到的每一分钱都可点击验证。",
  },
  completed_dispatched: {
    en: "Audit complete · dispute letter exported. Every dollar you saw is click-provable.",
    zh: "审计完成 · 争议信已导出。你看到的每一分钱都可点击验证。",
  },
  declined_banner: { en: "Nothing was sent.", zh: "没有发送任何东西。" },

  // proof receipt modal
  proof_title: { en: "Proof Receipt", zh: "证明收据" },
  proof_valid: { en: "✓ signature valid", zh: "✓ 签名有效" },
  proof_invalid: { en: "✗ INVALID", zh: "✗ 无效" },
  proof_operand: { en: "operand", zh: "操作数" },
  proof_value: { en: "value", zh: "数值" },
  proof_provenance: { en: "provenance", zh: "来源" },
  proof_constant: { en: "constant", zh: "常量" },
  proof_sig: { en: "HMAC-SHA256 signature", zh: "HMAC-SHA256 签名" },
  proof_meta: { en: "receipt {id} · signed by key {key}", zh: "收据 {id} · 由密钥 {key} 签名" },
  close: { en: "Close", zh: "关闭" },

  // clarify gate
  clarify_title: { en: "⏸ Quick check before we continue", zh: "⏸ 继续前的快速确认" },
  clarify_read_as: { en: "read as {raw} at {locator}", zh: "在 {locator} 处被识别为 {raw}" },
  clarify_placeholder: { en: "correct value, e.g. 2", zh: "正确值，例如 2" },
  clarify_confirm: { en: "Confirm & continue", zh: "确认并继续" },

  // approval gate
  approval_title: { en: "Approve this dispute letter?", zh: "批准这封争议信吗？" },
  approval_excluded: {
    en: "{n} unverifiable finding(s) were excluded from the letter — Provenant does not dispute what it cannot prove.",
    zh: "已从信中剔除 {n} 项无法验证的发现 —— Provenant 不会争议它无法证明的东西。",
  },
  approval_no_letter: { en: "No letter was drafted.", zh: "未起草任何信件。" },
  approval_decline: { en: "Don’t send", zh: "先不发送" },
  approval_approve: { en: "Approve & export", zh: "批准并导出" },
  approval_note: {
    en: "Provenant never sends on your behalf — approval exports the letter for you to send.",
    zh: "Provenant 绝不替你发送 —— 批准只是把信导出，供你自己发送。",
  },
  letter_subject_prefix: { en: "Billing dispute — statement", zh: "账单争议 · 结算单" },
  letter_note: {
    en: "Shown in your language; adjust to the recipient’s language before sending.",
    zh: "按你的界面语言显示；发送前可按收件方语言调整。",
  },

  // accessibility
  a11y_lang: { en: "Language", zh: "语言" },

  // errors (localized; raw detail goes to the console, not the UI)
  err_load: { en: "Couldn’t load the demo bill.", zh: "无法加载演示账单。" },
  err_start: { en: "Couldn’t start the audit.", zh: "无法启动审计。" },
  err_action: { en: "That action failed. Please try again.", zh: "操作失败，请重试。" },
  err_receipt: { en: "Couldn’t load that receipt.", zh: "无法加载该收据。" },
  err_stream: { en: "Live updates were interrupted.", zh: "实时更新中断了。" },
  err_upload: { en: "That file isn’t a valid bill JSON (needs a non-empty 'lines' array).", zh: "该文件不是有效的账单 JSON（需要非空的 'lines' 数组）。" },
};

export function t(lang: Lang, key: string, params?: Record<string, string | number>): string {
  const entry = UI[key];
  let text = entry ? entry[lang] : key;
  if (params) for (const [k, v] of Object.entries(params)) text = text.replaceAll(`{${k}}`, String(v));
  return text;
}

// --- dynamic localizers (from structured fields) ---------------------------

const STATUS: Record<string, Pair> = {
  created: { en: "Starting", zh: "启动中" },
  auditing: { en: "Auditing", zh: "审计中" },
  verifying: { en: "Verifying", zh: "校验中" },
  drafting: { en: "Drafting", zh: "起草中" },
  awaiting_clarification: { en: "Needs your input", zh: "需要你确认" },
  awaiting_approval: { en: "Awaiting approval", zh: "等待批准" },
  completed: { en: "Completed", zh: "已完成" },
  dispute_declined: { en: "Declined", zh: "已拒绝" },
  halted_budget: { en: "Budget halted", zh: "预算熔断" },
  failed: { en: "Failed", zh: "失败" },
};

export function fmtStatus(status: string, lang: Lang): string {
  return STATUS[status]?.[lang] ?? status;
}

const VERDICT: Record<string, { pair: Pair; cls: string }> = {
  supported: { pair: { en: "proven", zh: "已证明" }, cls: "v-supported" },
  needs_human: { pair: { en: "needs review", zh: "待复核" }, cls: "v-needs" },
  quarantined: { pair: { en: "cannot verify", zh: "无法验证" }, cls: "v-quar" },
};

export function fmtVerdict(verdict: string | null, lang: Lang): { label: string; cls: string } | null {
  if (!verdict || !VERDICT[verdict]) return null;
  return { label: VERDICT[verdict].pair[lang], cls: VERDICT[verdict].cls };
}

const FINDING_TYPE: Record<string, Pair> = {
  line_math_error: { en: "line math error", zh: "行算术错误" },
  duplicate_charge: { en: "duplicate charge", zh: "重复收费" },
  unbundling_violation: { en: "unbundling", zh: "拆分收费" },
  total_mismatch: { en: "total mismatch", zh: "总额不符" },
  tax_error: { en: "tax error", zh: "税额错误" },
  quantity_anomaly: { en: "quantity anomaly", zh: "数量异常" },
};

function fmtType(type: string, lang: Lang): string {
  return FINDING_TYPE[type]?.[lang] ?? type;
}

export function fmtGuardrail(name: string, lang: Lang): string {
  if (name === "prompt_injection") return lang === "zh" ? "提示词注入已拦截" : "Prompt injection blocked";
  if (name === "pii_scrub") return lang === "zh" ? "已在调用模型前脱敏 PII" : "PII redacted before model use";
  return name;
}

export function fmtFinding(f: Finding, lang: Lang): { title: string; explanation: string } {
  const lines = f.line_ids.join(", ");
  const claimed = f.claimed_value ? `$${f.claimed_value}` : "";
  const correct = f.correct?.display ?? "";
  const delta = f.delta?.display ?? "";
  if (lang === "en") {
    switch (f.type) {
      case "line_math_error":
        return { title: `Line ${lines}: amount ≠ qty × unit price`, explanation: `Billed ${claimed}, but the line re-computes to ${correct} (overcharge ${delta}).` };
      case "duplicate_charge":
        return { title: `Charge billed ${f.line_ids.length}×`, explanation: `The same ${claimed} charge appears on lines ${lines}; ${delta} is a probable duplicate.` };
      case "unbundling_violation":
        return { title: f.citation ? `Possible unbundling — ${f.citation.title}` : "Possible unbundling", explanation: `${claimed} for the component code appears already included in the comprehensive service (overcharge ${delta}).` };
      case "total_mismatch":
        return { title: "Bill total ≠ sum of its lines", explanation: `The bill totals ${claimed}, but its lines re-add to ${correct}.` };
      default:
        return { title: f.title || fmtType(f.type, lang), explanation: f.explanation ?? "" };
    }
  }
  switch (f.type) {
    case "line_math_error":
      return { title: `第 ${lines} 行：金额 ≠ 数量 × 单价`, explanation: `账单收取 ${claimed}，但按行重算应为 ${correct}（多收 ${delta}）。` };
    case "duplicate_charge":
      return { title: `同一费用被收取 ${f.line_ids.length} 次`, explanation: `同一笔 ${claimed} 的费用出现在第 ${lines} 行；其中 ${delta} 疑似重复。` };
    case "unbundling_violation":
      return { title: f.citation ? `可能的拆分收费 —— ${f.citation.title}` : "可能的拆分收费", explanation: `组件项收取 ${claimed}，但其似乎已包含在综合服务项中（多收 ${delta}）。` };
    case "total_mismatch":
      return { title: "账单总额 ≠ 各行之和", explanation: `账单总额为 ${claimed}，但各行重算之和为 ${correct}。` };
    default:
      return { title: fmtType(f.type, lang), explanation: "" };
  }
}

export function fmtLetter(letter: Letter, findings: Finding[], lang: Lang): string {
  const zh = lang === "zh";
  const included = findings.filter((f) => letter.included_finding_ids.includes(f.finding_id));
  const out: string[] = [];
  if (zh) {
    out.push("致 账单部门：", "");
    out.push("我正式对随附账单中的若干收费提出争议。逐项核对发现以下具体差异，每一项均附上其对应金额：", "");
    if (included.length) out.push("逐项差异：");
  } else {
    out.push("To the billing department,", "");
    out.push("I am writing to formally dispute several charges on the enclosed statement. An itemized review identified the specific discrepancies below, each with the exact figure it concerns:", "");
    if (included.length) out.push("Itemized discrepancies:");
  }
  for (const f of included) {
    if (f.delta?.status !== "verified") continue;
    const { title } = fmtFinding(f, lang);
    const cite = f.citation ? (zh ? `（依据 ${f.citation.title}）` : ` (per ${f.citation.title})`) : "";
    out.push(
      zh
        ? `  • ${title}：多收 ${f.delta.display}${cite}  [收据 ${f.delta.receipt_id}]`
        : `  • ${title}: overcharge of ${f.delta.display}${cite}. [receipt ${f.delta.receipt_id}]`,
    );
  }
  out.push("");
  if (letter.disputed_total_display) {
    out.push(
      zh
        ? `争议总额：${letter.disputed_total_display}。`
        : `Total amount disputed: ${letter.disputed_total_display}.`,
      "",
    );
  }
  if (zh) {
    out.push("请复核以上逐项差异并出具更正后的账单。如需任何进一步材料，我乐意提供。", "", "此致", "[你的姓名]");
  } else {
    out.push(
      "Please review the itemized discrepancies above and issue a corrected statement. I am happy to provide any further documentation needed.",
      "",
      "Sincerely,",
      "[Your name]",
    );
  }
  return out.join("\n");
}

export function fmtClarify(c: ClarifyRequest, lang: Lang): string {
  return lang === "zh"
    ? `${c.locator} 处的数值被识别为「${c.raw}」但无法确认。正确值是多少？`
    : `The value at ${c.locator} was read as “${c.raw}” but could not be confirmed. What is the correct value?`;
}

export function fmtEvent(e: TimelineEvent, lang: Lang): string {
  const key = `${e.node}/${e.kind}`;
  const d = e.data as Record<string, number | string | undefined>;
  const zh = lang === "zh";
  switch (key) {
    case "guardrail/blocked":
      return zh ? "提示词注入已拦截 (OWASP LLM01) —— 审计照常进行" : "Prompt injection blocked (OWASP LLM01) — audit proceeds on the bill data only";
    case "guardrail/ok":
      return zh ? "输入已筛查 —— 未发现注入" : "Input screened — no injection detected";
    case "guardrail/pii":
      return zh ? "已在调用模型前脱敏 PII (OWASP LLM02)" : "PII redacted before any model use (OWASP LLM02)";
    case "extract/ok":
      return zh ? `已抽取 ${d.lines ?? "?"} 个行项目` : `Extracted ${d.lines ?? "?"} line items`;
    case "clarify/interrupt":
      return zh ? "发现一个低置信度数值，需要你确认" : "A low-confidence value needs your confirmation";
    case "clarify/resolved":
      return zh ? "数值已确认" : "Clarification resolved";
    case "audit/finding":
      return zh ? `发现：${fmtType(String(d.finding_type), "zh")}` : `Finding: ${fmtType(String(d.finding_type), "en")}`;
    case "verify/ok": {
      const faith =
        typeof d.faithfulness === "number"
          ? ` · ${zh ? "忠实度" : "faithfulness"} ${Math.round(d.faithfulness * 100)}%`
          : "";
      const counts = zh
        ? `${d.supported ?? 0} 已证明 · ${d.needs_human ?? 0} 待复核 · ${d.quarantined ?? 0} 已隔离`
        : `${d.supported ?? 0} supported · ${d.needs_human ?? 0} need review · ${d.quarantined ?? 0} quarantined`;
      return counts + faith;
    }
    case "draft/ok":
      return zh ? "已起草争议信 —— 等待你的批准" : "Drafted dispute letter — awaiting your approval";
    case "approval/approved":
      return zh ? "你已批准发送争议信" : "You approved sending the dispute letter";
    case "approval/declined":
      return zh ? "你已拒绝发送" : "You declined to send";
    case "finalize/completed":
      return zh ? "争议信已导出待发送" : "Letter exported for sending";
    case "finalize/declined":
      return zh ? "你已拒绝发送，未派发任何内容" : "You declined to send. Nothing was dispatched.";
    case "budget/halted":
      return zh ? "已达成本上限，运行已停止" : "Cost ceiling reached — run halted";
    default:
      return e.summary; // honest fallback to the backend's text
  }
}
