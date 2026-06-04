// Wire types — mirror provenant.api.serialize. Money is always a string.

export type FigureStatus = "verified" | "quarantined";

export interface Figure {
  status: FigureStatus;
  display?: string | null;
  value?: string | null;
  receipt_id?: string | null;
  formula_id?: string | null;
  reason?: string | null;
}

export interface Citation {
  rule_id: string;
  pack: string;
  pack_version: string;
  title: string;
  source: string;
}

export interface Finding {
  finding_id: string;
  type: string;
  severity: string;
  title: string;
  explanation: string;
  line_ids: string[];
  claimed_value: string | null;
  claimed_span_id: string | null;
  correct: Figure | null;
  delta: Figure | null;
  citation: Citation | null;
  verdict: string | null;
}

export interface Cell {
  raw: string;
  value: string | null;
  confidence: number;
  span_id: string;
  locator: string;
}

export interface LineItem {
  line_id: string;
  code: string | null;
  description: string;
  qty: Cell;
  unit_price: Cell;
  amount: Cell;
  service_date: string | null;
}

export interface CaseFile {
  case_id: string;
  doc_id: string;
  doc_type: string;
  currency: string;
  line_items: LineItem[];
  subtotal: Cell | null;
  tax: Cell | null;
  total: Cell | null;
}

export interface TimelineEvent {
  seq: number;
  node: string;
  kind: string;
  summary: string;
  data: Record<string, unknown>;
}

export interface ClarifyRequest {
  span_id: string;
  locator: string;
  raw: string;
  question: string;
}

export interface Pending {
  kind: "clarify" | "approval";
  message: string;
  clarify: ClarifyRequest | null;
}

export interface Letter {
  subject: string;
  body: string;
  cited_receipt_ids: string[];
  disputed_total_display: string | null;
  included_finding_ids: string[];
  excluded_finding_ids: string[];
}

export interface Verification {
  book_intact: boolean;
  supported: number;
  needs_human: number;
  quarantined: number;
  total_supported: boolean;
}

export interface GuardrailEvent {
  guardrail: string;
  action: string;
  hits: { rule: string; owasp: string; detail: string; excerpt?: string | null }[];
}

export interface Cost {
  spent_usd?: string;
  max_cost_usd?: string;
  spent_tokens?: number;
  max_tokens?: number;
  calls?: number;
  fraction_used?: number;
}

export interface AuditView {
  thread_id: string;
  case_id: string;
  status: string;
  provider_name: string;
  casefile: CaseFile | null;
  findings: Finding[];
  total_overcharge: Figure | null;
  verification: Verification | null;
  guardrail_events: GuardrailEvent[];
  timeline: TimelineEvent[];
  pending: Pending | null;
  letter: Letter | null;
  cost: Cost;
  dispatched: boolean;
  error: string | null;
}

export interface ReceiptInput {
  name: string;
  value: string;
  origin: string;
  source_span_id: string | null;
  derived_from_receipt_id: string | null;
}

export interface Receipt {
  receipt_id: string;
  formula_id: string;
  formula_expr: string;
  inputs: ReceiptInput[];
  output: string;
  unit: string;
  created_at: string;
  key_id: string;
  signature: string;
  verified: boolean;
}

export interface DemoBill {
  name: string;
  upload: Record<string, unknown>;
  expected_overcharge: string;
  has_prompt_injection: boolean;
}
