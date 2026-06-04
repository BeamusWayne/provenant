import { useCallback, useEffect, useRef, useState } from "react";

import { approve, clarify, getDemoBill, getReceipt, startAudit, streamAudit } from "./api";
import type { StartRequest } from "./api";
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
  const [errorKey, setErrorKey] = useState<string | null>(null);
  const disposer = useRef<(() => void) | null>(null);
  const retries = useRef(0);
  const seen = useRef(0); // timeline events received so far (reconnect cursor)

  useEffect(() => {
    getDemoBill()
      .then(setDemo)
      .catch((e) => {
        console.error(e);
        setErrorKey("err_load");
      });
    return () => disposer.current?.();
  }, []);

  const openStream = useCallback((tid: string, fromSeq: number) => {
    disposer.current?.();
    setStreaming(true);
    disposer.current = streamAudit(tid, fromSeq, {
      onTimeline: (e) => {
        seen.current += 1;
        setTimeline((prev) => [...prev, e]);
      },
      onState: setView,
      onDone: () => {
        retries.current = 0;
        setStreaming(false);
      },
      onError: () => {
        if (retries.current < 2) {
          retries.current += 1;
          window.setTimeout(() => openStream(tid, seen.current), 600);
        } else {
          retries.current = 0;
          setErrorKey("err_stream");
          setStreaming(false);
        }
      },
    });
  }, []);

  // Start an audit from any source (the demo bill, or an uploaded bill).
  const begin = useCallback(
    async (body: StartRequest, errKey: string) => {
      setErrorKey(null);
      setView(null);
      setTimeline([]);
      seen.current = 0;
      retries.current = 0;
      try {
        const res = await startAudit(body);
        setThreadId(res.thread_id);
        openStream(res.thread_id, 0);
      } catch (e) {
        console.error(e);
        setErrorKey(errKey);
      }
    },
    [openStream],
  );

  const startDemo = useCallback(() => begin({ use_demo: true }, "err_start"), [begin]);

  const onUpload = useCallback(
    async (file: File) => {
      try {
        const upload = JSON.parse(await file.text()) as Record<string, unknown>;
        if (!Array.isArray(upload.lines) || upload.lines.length === 0) {
          setErrorKey("err_upload");
          return;
        }
        await begin({ upload }, "err_upload");
      } catch (e) {
        console.error(e);
        setErrorKey("err_upload");
      }
    },
    [begin],
  );

  const onClarify = useCallback(
    async (value: string) => {
      if (!threadId) return;
      setBusy(true);
      try {
        await clarify(threadId, value);
        openStream(threadId, seen.current);
      } catch (e) {
        console.error(e);
        setErrorKey("err_action");
      } finally {
        setBusy(false);
      }
    },
    [threadId, openStream],
  );

  const onApprove = useCallback(
    async (approved: boolean) => {
      if (!threadId) return;
      setBusy(true);
      try {
        await approve(threadId, approved);
        openStream(threadId, seen.current);
      } catch (e) {
        console.error(e);
        setErrorKey("err_action");
      } finally {
        setBusy(false);
      }
    },
    [threadId, openStream],
  );

  const openReceipt = useCallback(
    async (id: string) => {
      if (!threadId) return;
      try {
        setReceipt(await getReceipt(threadId, id));
      } catch (e) {
        console.error(e);
        setErrorKey("err_receipt");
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

      {errorKey && <div className="error-bar">⚠ {t(errorKey)}</div>}

      {!threadId ? (
        <Landing demo={demo} onStart={startDemo} onUpload={onUpload} />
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
        <ApprovalGate
          letter={view?.letter ?? null}
          findings={view?.findings ?? []}
          onDecision={onApprove}
          busy={busy}
        />
      )}
    </div>
  );
}

function Landing({
  demo,
  onStart,
  onUpload,
}: {
  demo: DemoBill | null;
  onStart: () => void;
  onUpload: (file: File) => void;
}) {
  const { t } = useI18n();
  const lineCount = (demo?.upload.lines as unknown[] | undefined)?.length ?? 0;

  const downloadTemplate = () => {
    if (!demo) return;
    const blob = new Blob([JSON.stringify(demo.upload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "provenant-demo-bill.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <main className="landing">
      <h1>{t("landing_title")}</h1>
      <p className="landing-sub">{t("landing_sub")}</p>
      <ul className="landing-beats">
        <li>⛔ {t("beat_injection")}</li>
        <li>⚑ {t("beat_overcharge")}</li>
        <li>✓ {t("beat_approval")}</li>
      </ul>

      <div className="landing-actions">
        <button type="button" className="cta" onClick={onStart} disabled={!demo}>
          {demo ? t("cta") : t("cta_loading")}
        </button>
        <span className="landing-or">{t("cta_or")}</span>
        <label className="upload-btn">
          {t("cta_upload")}
          <input
            type="file"
            accept=".json,application/json"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onUpload(f);
              e.target.value = "";
            }}
          />
        </label>
      </div>

      {demo && (
        <div className="landing-meta">
          {t("landing_meta", { n: lineCount })} ·{" "}
          <button type="button" className="link-btn" onClick={downloadTemplate}>
            {t("template_download")}
          </button>
        </div>
      )}
    </main>
  );
}
