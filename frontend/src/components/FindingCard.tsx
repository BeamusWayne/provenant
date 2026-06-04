import type { Finding } from "../types";
import { FigureChip } from "./FigureChip";

const VERDICT: Record<string, { label: string; cls: string }> = {
  supported: { label: "proven", cls: "v-supported" },
  needs_human: { label: "needs review", cls: "v-needs" },
  quarantined: { label: "cannot verify", cls: "v-quar" },
};

export function FindingCard({
  finding,
  onOpenReceipt,
  onHover,
}: {
  finding: Finding;
  onOpenReceipt: (receiptId: string) => void;
  onHover: (lineIds: string[]) => void;
}) {
  const verdict = finding.verdict ? VERDICT[finding.verdict] : null;
  return (
    <div
      className="finding-card"
      onMouseEnter={() => onHover(finding.line_ids)}
      onMouseLeave={() => onHover([])}
    >
      <div className="finding-head">
        <span className={`severity sev-${finding.severity}`} />
        <h4>{finding.title}</h4>
        {verdict && <span className={`verdict ${verdict.cls}`}>{verdict.label}</span>}
      </div>
      <p className="finding-explain">{finding.explanation}</p>
      <div className="finding-figures">
        {finding.claimed_value && (
          <div className="fig">
            <label>billed</label>
            <span className="billed">${finding.claimed_value}</span>
          </div>
        )}
        {finding.correct && (
          <div className="fig">
            <label>correct</label>
            <FigureChip figure={finding.correct} onOpen={onOpenReceipt} />
          </div>
        )}
        {finding.delta && (
          <div className="fig">
            <label>overcharge</label>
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
