import { useI18n } from "../i18n/i18n";
import type { Figure } from "../types";

// The heart of the UX: a money figure is either a click-to-verify Proof Receipt
// (green), or a grey "cannot verify" quarantine chip — never a bare assertion.
export function FigureChip({
  figure,
  onOpen,
}: {
  figure: Figure | null | undefined;
  onOpen?: (receiptId: string) => void;
}) {
  const { t } = useI18n();
  if (!figure) return null;

  // Defensive: a 'verified' figure without a receipt id cannot be proven, so it
  // falls through to the quarantine chip rather than rendering as a proof.
  if (figure.status === "verified" && figure.receipt_id) {
    const receiptId = figure.receipt_id;
    return (
      <button
        type="button"
        className="chip chip-verified"
        title={t("chip_verify_hint")}
        onClick={() => onOpen?.(receiptId)}
      >
        <span className="chip-amount">{figure.display}</span>
        <span className="chip-badge">{t("chip_proof")}</span>
      </button>
    );
  }

  return (
    <span className="chip chip-quarantined" title={figure.reason ?? t("chip_cannot_verify")}>
      {t("chip_cannot_verify")}
    </span>
  );
}
