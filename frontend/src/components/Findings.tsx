import { useI18n } from "../i18n/i18n";
import type { Figure, Finding, Verification } from "../types";
import { FindingCard } from "./FindingCard";

function TotalCard({ total, onOpen }: { total: Figure; onOpen: (id: string) => void }) {
  const { t } = useI18n();
  if (total.status !== "verified") {
    return (
      <div className="total-card total-quar">
        <label>{t("total_label_quar")}</label>
        <div className="total-amount muted">{t("chip_cannot_verify")}</div>
      </div>
    );
  }
  return (
    <button
      type="button"
      className="total-card"
      onClick={() => total.receipt_id && onOpen(total.receipt_id)}
      title={t("chip_verify_hint")}
    >
      <label>{t("total_label")}</label>
      <div className="total-amount">{total.display}</div>
      <div className="total-badge">{t("total_click")}</div>
    </button>
  );
}

export function Findings({
  findings,
  total,
  verification,
  onOpenReceipt,
  onHover,
}: {
  findings: Finding[];
  total: Figure | null;
  verification: Verification | null;
  onOpenReceipt: (receiptId: string) => void;
  onHover: (lineIds: string[]) => void;
}) {
  const { t } = useI18n();
  return (
    <section className="findings">
      {total && <TotalCard total={total} onOpen={onOpenReceipt} />}
      {verification && (
        <div className="verify-summary">
          <span className="v-supported">{t("v_proven", { n: verification.supported })}</span> ·{" "}
          <span className="v-needs">{t("v_review", { n: verification.needs_human })}</span> ·{" "}
          <span className="v-quar">{t("v_quar", { n: verification.quarantined })}</span> · {t("ledger")}{" "}
          {verification.book_intact ? (
            <span className="ledger-ok">{t("ledger_intact")}</span>
          ) : (
            <span className="ledger-bad">{t("ledger_broken")}</span>
          )}
        </div>
      )}
      {findings.map((f) => (
        <FindingCard key={f.finding_id} finding={f} onOpenReceipt={onOpenReceipt} onHover={onHover} />
      ))}
      {findings.length === 0 && <div className="no-findings">{t("no_findings")}</div>}
    </section>
  );
}
