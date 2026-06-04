import { useCallback, useEffect, useRef, useState } from "react";

import { approve, clarify, getDemoBill, getReceipt, startAudit, streamAudit } from "./api";
import { ApprovalGate } from "./components/ApprovalGate";
import { BillPane } from "./components/BillPane";
import { ClarifyModal } from "./components/ClarifyModal";
import { CostMeter } from "./components/CostMeter";
import { Findings } from "./components/Findings";
import { GuardrailBanner } from "./components/GuardrailBanner";
import { LangToggle } from "./components/LangToggle";
import { ProofReceiptModal } from "./components/ProofReceiptModal";
import { StatusBadge } from "./components/StatusBadge";
import { Timeline } from "./components/Timeline";
import { useI18n } from "./i18n/i18n";
import type { AuditView, DemoBill, Receipt, TimelineEvent } from "./types";

export function App() {
  const { t } = useI18n();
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
            <div className="brand-tag">{t("brand_tag")}</div>
          </div>
        </div>
        <div className="header-right">
          {view && <StatusBadge status={view.status} />}
          {view && <CostMeter cost={view.cost} />}
          <LangToggle />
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
            providerName={view?.provider_name ?? ""}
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
                ✓ {view.dispatched ? t("completed_dispatched") : t("completed_banner")}
              </div>
            )}
            {view?.status === "dispute_declined" && (
              <div className="declined-banner">{t("declined_banner")}</div>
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
  const { t } = useI18n();
  const lineCount = (demo?.upload.lines as unknown[] | undefined)?.length ?? 0;
  return (
    <main className="landing">
      <h1>{t("landing_title")}</h1>
      <p className="landing-sub">{t("landing_sub")}</p>
      <ul className="landing-beats">
        <li>⛔ {t("beat_injection")}</li>
        <li>⚑ {t("beat_overcharge")}</li>
        <li>✓ {t("beat_approval")}</li>
      </ul>
      <button type="button" className="cta" onClick={onStart} disabled={!demo}>
        {demo ? t("cta") : t("cta_loading")}
      </button>
      {demo && <div className="landing-meta">{t("landing_meta", { n: lineCount })}</div>}
    </main>
  );
}
