import { fmtLetter } from "../i18n/dict";
import { useI18n } from "../i18n/i18n";
import type { Finding, Letter } from "../types";

// The approval gate: nothing leaves without the user's sign-off. Provenant never
// transmits on the user's behalf — approval exports the letter. The letter is
// rendered in the current UI language from the receipt-backed findings.
export function ApprovalGate({
  letter,
  findings,
  onDecision,
  busy,
}: {
  letter: Letter | null;
  findings: Finding[];
  onDecision: (approved: boolean) => void;
  busy: boolean;
}) {
  const { t, lang } = useI18n();
  const subject = letter
    ? letter.subject.replace("Billing dispute — statement", t("letter_subject_prefix"))
    : "";
  return (
    <div className="modal-backdrop">
      <div className="modal approval" role="dialog" aria-modal="true" aria-labelledby="approval-title">
        <h3 id="approval-title">{t("approval_title")}</h3>
        {letter ? (
          <>
            <div className="letter">
              <div className="letter-subject">{subject}</div>
              <pre className="letter-body">{fmtLetter(letter, findings, lang)}</pre>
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
