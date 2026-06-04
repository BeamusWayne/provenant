import { useCallback, useEffect, useRef, useState } from "react";

import { approve, clarify, getDemoBill, getReceipt, startAudit, streamAudit } from "./api";
import { ApprovalGate } from "./components/ApprovalGate";
import { BillPane } from "./components/BillPane";
import { ClarifyModal } from "./components/ClarifyModal";
import { CostMeter } from "./components/CostMeter";
import { Findings } from "./components/Findings";
import { GuardrailBanner } from "./components/GuardrailBanner";
import { ProofReceiptModal } from "./components/ProofReceiptModal";
import { StatusBadge } from "./components/StatusBadge";
import { Timeline } from "./components/Timeline";
import type { AuditView, DemoBill, Receipt, TimelineEvent } from "./types";

export function App() {
  const [demo, setDemo] = useState<DemoBill | null>(null);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [view, setView] = useState<AuditView | null>(null);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [highlight, setHighlight] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const disposer = useRef<(() => void) | null>(null);

  useEffect(() => {
    getDemoBill().then(setDemo).catch((e) => setError(String(e)));
    return () => disposer.current?.();
  }, []);

  const openStream = useCallback((tid: string, fromSeq: number) => {
    disposer.current?.();
    setStreaming(true);
    disposer.current = streamAudit(tid, fromSeq, {
      onTimeline: (e) => setTimeline((prev) => [...prev, e]),
      onState: setView,
      onDone: () => setStreaming(false),
      onError: (m) => {
        setError(m);
        setStreaming(false);
      },
    });
  }, []);

  const start = useCallback(async () => {
    setError(null);
    setView(null);
    setTimeline([]);
    try {
      const res = await startAudit({ use_demo: true });
      setThreadId(res.thread_id);
      openStream(res.thread_id, 0);
    } catch (e) {
      setError(String(e));
    }
  }, [openStream]);

  const onClarify = useCallback(
    async (value: string) => {
      if (!threadId) return;
      setBusy(true);
      try {
        await clarify(threadId, value);
        openStream(threadId, timeline.length);
      } catch (e) {
        setError(String(e));
      } finally {
        setBusy(false);
      }
    },
    [threadId, timeline.length, openStream],
  );

  const onApprove = useCallback(
    async (approved: boolean) => {
      if (!threadId) return;
      setBusy(true);
      try {
        await approve(threadId, approved);
        openStream(threadId, timeline.length);
      } catch (e) {
        setError(String(e));
      } finally {
        setBusy(false);
      }
    },
    [threadId, timeline.length, openStream],
  );

  const openReceipt = useCallback(
    async (id: string) => {
      if (!threadId) return;
      try {
        setReceipt(await getReceipt(threadId, id));
      } catch (e) {
        setError(String(e));
      }
    },
    [threadId],
  );

  const pending = !streaming ? view?.pending : null;

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">◈</span>
          <div>
            <div className="brand-name">Provenant</div>
            <div className="brand-tag">prove every number — the agent that refuses to bluff</div>
          </div>
        </div>
        <div className="header-right">
          {view && <StatusBadge status={view.status} />}
          {view && <CostMeter cost={view.cost} />}
        </div>
      </header>

      {error && <div className="error-bar">⚠ {error}</div>}

      {!threadId ? (
        <Landing demo={demo} onStart={start} />
      ) : (
        <main className="cockpit">
          <BillPane
            casefile={view?.casefile ?? null}
            highlight={highlight}
            providerName={view?.provider_name ?? "the provider"}
          />
          <div className="rail">
            {view && <GuardrailBanner events={view.guardrail_events} />}
            <Timeline events={timeline} />
            {view && (
              <Findings
                findings={view.findings}
                total={view.total_overcharge}
                verification={view.verification}
                onOpenReceipt={openReceipt}
                onHover={setHighlight}
              />
            )}
            {view?.status === "completed" && (
              <div className="completed-banner">
                ✓ Audit complete{view.dispatched ? " · dispute letter exported" : ""}. Every dollar
                you saw is click-provable.
              </div>
            )}
            {view?.status === "dispute_declined" && (
              <div className="declined-banner">Nothing was sent.</div>
            )}
          </div>
        </main>
      )}

      {receipt && <ProofReceiptModal receipt={receipt} onClose={() => setReceipt(null)} />}
      {pending?.kind === "clarify" && pending.clarify && (
        <ClarifyModal request={pending.clarify} onSubmit={onClarify} busy={busy} />
      )}
      {pending?.kind === "approval" && (
        <ApprovalGate letter={view?.letter ?? null} onDecision={onApprove} busy={busy} />
      )}
    </div>
  );
}

function Landing({ demo, onStart }: { demo: DemoBill | null; onStart: () => void }) {
  return (
    <main className="landing">
      <h1>This $4,200 bill feels wrong. Let’s prove it.</h1>
      <p className="landing-sub">
        Provenant re-derives every line from your documents and the billing rules, and shows each
        figure as a <strong>click-to-verify Proof Receipt</strong>. The model is forbidden from
        doing arithmetic — any number it can’t back is shown as “cannot verify”, never as fact.
      </p>
      <ul className="landing-beats">
        <li>⛔ A planted prompt-injection in the bill is blocked on screen</li>
        <li>⚑ Duplicate & unbundling overcharges, each with a signed receipt</li>
        <li>✓ Nothing is sent without your approval</li>
      </ul>
      <button type="button" className="cta" onClick={onStart} disabled={!demo}>
        {demo ? "Audit the demo bill →" : "Loading…"}
      </button>
      {demo && (
        <div className="landing-meta">
          synthetic bill · {(demo.upload.lines as unknown[])?.length ?? 0} lines · PII-free
        </div>
      )}
    </main>
  );
}
