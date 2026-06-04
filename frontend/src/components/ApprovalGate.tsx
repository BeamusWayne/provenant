import type { Letter } from "../types";

// The approval gate: nothing leaves without the user's sign-off. Provenant never
// transmits on the user's behalf — approval exports the letter.
export function ApprovalGate({
  letter,
  onDecision,
  busy,
}: {
  letter: Letter | null;
  onDecision: (approved: boolean) => void;
  busy: boolean;
}) {
  return (
    <div className="modal-backdrop">
      <div className="modal approval">
        <h3>Approve this dispute letter?</h3>
        {letter ? (
          <>
            <div className="letter">
              <div className="letter-subject">{letter.subject}</div>
              <pre className="letter-body">{letter.body}</pre>
            </div>
            {letter.excluded_finding_ids.length > 0 && (
              <div className="excluded">
                {letter.excluded_finding_ids.length} unverifiable finding(s) were excluded from the
                letter — Provenant does not dispute what it cannot prove.
              </div>
            )}
          </>
        ) : (
          <p className="muted">No letter was drafted.</p>
        )}
        <div className="approval-actions">
          <button type="button" className="btn-decline" disabled={busy} onClick={() => onDecision(false)}>
            Don&apos;t send
          </button>
          <button type="button" className="btn-approve" disabled={busy} onClick={() => onDecision(true)}>
            Approve &amp; export
          </button>
        </div>
        <div className="muted small">
          Provenant never sends on your behalf — approval exports the letter for you to send.
        </div>
      </div>
    </div>
  );
}
