import type { Figure, Finding, Verification } from "../types";
import { FindingCard } from "./FindingCard";

function TotalCard({ total, onOpen }: { total: Figure; onOpen: (id: string) => void }) {
  if (total.status !== "verified") {
    return (
      <div className="total-card total-quar">
        <label>Total overcharge</label>
        <div className="total-amount muted">cannot verify</div>
      </div>
    );
  }
  return (
    <button
      type="button"
      className="total-card"
      onClick={() => total.receipt_id && onOpen(total.receipt_id)}
      title="Click to verify — open the Proof Receipt"
    >
      <label>Total provable overcharge</label>
      <div className="total-amount">{total.display}</div>
      <div className="total-badge">✓ click to verify</div>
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
  return (
    <section className="findings">
      {total && <TotalCard total={total} onOpen={onOpenReceipt} />}
      {verification && (
        <div className="verify-summary">
          <span className="v-supported">{verification.supported} proven</span> ·{" "}
          <span className="v-needs">{verification.needs_human} need review</span> ·{" "}
          <span className="v-quar">{verification.quarantined} quarantined</span> · ledger{" "}
          {verification.book_intact ? (
            <span className="ledger-ok">intact</span>
          ) : (
            <span className="ledger-bad">BROKEN</span>
          )}
        </div>
      )}
      {findings.map((f) => (
        <FindingCard
          key={f.finding_id}
          finding={f}
          onOpenReceipt={onOpenReceipt}
          onHover={onHover}
        />
      ))}
      {findings.length === 0 && <div className="no-findings">No overcharges found on this bill.</div>}
    </section>
  );
}
