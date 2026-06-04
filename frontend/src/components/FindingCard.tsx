import { fmtFinding, fmtVerdict } from "../i18n/dict";
import { useI18n } from "../i18n/i18n";
import type { Finding } from "../types";
import { FigureChip } from "./FigureChip";

export function FindingCard({
  finding,
  onOpenReceipt,
  onHover,
}: {
  finding: Finding;
  onOpenReceipt: (receiptId: string) => void;
  onHover: (lineIds: string[]) => void;
}) {
  const { t, lang } = useI18n();
  const verdict = fmtVerdict(finding.verdict, lang);
  const { title, explanation } = fmtFinding(finding, lang);
  return (
    <div
      className="finding-card"
      onMouseEnter={() => onHover(finding.line_ids)}
      onMouseLeave={() => onHover([])}
    >
      <div className="finding-head">
        <span className={`severity sev-${finding.severity}`} />
        <h4>{title}</h4>
        {verdict && <span className={`verdict ${verdict.cls}`}>{verdict.label}</span>}
      </div>
      <p className="finding-explain">{explanation}</p>
      <div className="finding-figures">
        {finding.claimed_value && (
          <div className="fig">
            <label>{t("fig_billed")}</label>
            <span
              className="billed"
              title={finding.claimed_span_id ? `source: ${finding.claimed_span_id}` : undefined}
            >
              ${finding.claimed_value}
            </span>
          </div>
        )}
        {finding.correct && (
          <div className="fig">
            <label>{t("fig_correct")}</label>
            <FigureChip figure={finding.correct} onOpen={onOpenReceipt} />
          </div>
        )}
        {finding.delta && (
          <div className="fig">
            <label>{t("fig_overcharge")}</label>
            <FigureChip figure={finding.delta} onOpen={onOpenReceipt} />
          </div>
        )}
      </div>
      {finding.citation && (
        <div className="citation">
          📑 {finding.citation.title} <span className="muted">· {finding.citation.source}</span>
        </div>
      )}
    </div>
  );
}
