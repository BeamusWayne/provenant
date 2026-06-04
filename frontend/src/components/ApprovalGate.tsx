import { useI18n } from "../i18n/i18n";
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
  const { t } = useI18n();
  return (
    <div className="modal-backdrop">
      <div className="modal approval" role="dialog" aria-modal="true" aria-labelledby="approval-title">
        <h3 id="approval-title">{t("approval_title")}</h3>
        {letter ? (
          <>
            <div className="letter">
              <div className="letter-subject">{letter.subject}</div>
              <pre className="letter-body">{letter.body}</pre>
            </div>
            <div className="muted small">{t("letter_note")}</div>
            {letter.excluded_finding_ids.length > 0 && (
              <div className="excluded">
                {t("approval_excluded", { n: letter.excluded_finding_ids.length })}
              </div>
            )}
          </>
        ) : (
          <p className="muted">{t("approval_no_letter")}</p>
        )}
        <div className="approval-actions">
          <button type="button" className="btn-decline" disabled={busy} onClick={() => onDecision(false)}>
            {t("approval_decline")}
          </button>
          <button type="button" className="btn-approve" disabled={busy} onClick={() => onDecision(true)}>
            {t("approval_approve")}
          </button>
        </div>
        <div className="muted small">{t("approval_note")}</div>
      </div>
    </div>
  );
}
