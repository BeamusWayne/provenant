// REST + SSE client for the Provenant API.

import type { AuditView, DemoBill, Receipt, TimelineEvent } from "./types";

async function json<T>(resp: Response): Promise<T> {
  if (!resp.ok) {
    const detail = await resp.text();
    throw new Error(`${resp.status}: ${detail}`);
  }
  return (await resp.json()) as T;
}

export async function getDemoBill(): Promise<DemoBill> {
  return json(await fetch("/api/demo-bill"));
}

export interface StartResponse {
  thread_id: string;
  case_id: string;
  status: string;
}

export interface StartRequest {
  use_demo?: boolean;
  upload?: Record<string, unknown>;
  provider_name?: string;
}

export async function startAudit(body: StartRequest): Promise<StartResponse> {
  return json(
    await fetch("/api/audits/start", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    }),
  );
}

export async function getAudit(threadId: string): Promise<AuditView> {
  return json(await fetch(`/api/audits/${threadId}`));
}

export async function clarify(threadId: string, value: string): Promise<StartResponse> {
  return json(
    await fetch(`/api/audits/${threadId}/clarify`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ value }),
    }),
  );
}

export async function approve(threadId: string, approved: boolean): Promise<StartResponse> {
  return json(
    await fetch(`/api/audits/${threadId}/approve`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ approved }),
    }),
  );
}

export async function getReceipt(threadId: string, receiptId: string): Promise<Receipt> {
  return json(await fetch(`/api/audits/${threadId}/receipts/${receiptId}`));
}

export interface StreamHandlers {
  onTimeline: (event: TimelineEvent) => void;
  onState: (view: AuditView) => void;
  onDone: () => void;
  onError?: (message: string) => void;
}

/**
 * Subscribe to the SSE stream. Returns a disposer. `fromSeq` lets a reconnect
 * (after clarify/approve) animate only the newly appended timeline events.
 */
export function streamAudit(threadId: string, fromSeq: number, handlers: StreamHandlers): () => void {
  const source = new EventSource(`/api/audits/${threadId}/stream?from_seq=${fromSeq}`);

  source.addEventListener("timeline", (e) => {
    handlers.onTimeline(JSON.parse((e as MessageEvent).data) as TimelineEvent);
  });
  source.addEventListener("state", (e) => {
    handlers.onState(JSON.parse((e as MessageEvent).data) as AuditView);
  });
  source.addEventListener("done", () => {
    handlers.onDone();
    source.close();
  });
  source.addEventListener("error", () => {
    handlers.onError?.("stream error");
    source.close();
  });

  return () => source.close();
}
