import { useEffect } from "react";

import { useI18n } from "../i18n/i18n";
import type { Receipt } from "../types";

// The money shot: tap any figure and see the exact source spans, the
// deterministic formula, and the signed hash proving the math was *run*.
export function ProofReceiptModal({ receipt, onClose }: { receipt: Receipt; onClose: () => void }) {
  const { t } = useI18n();
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal proof-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="proof-title"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="proof-header">
          <h3 id="proof-title">{t("proof_title")}</h3>
          <span className={receipt.verified ? "verified-badge" : "broken-badge"}>
            {receipt.verified ? t("proof_valid") : t("proof_invalid")}
          </span>
        </header>

        <div className="proof-output">
          {receipt.output} <span className="muted">{receipt.unit}</span>
        </div>
        <div className="proof-formula">
          <code>{receipt.formula_id}</code> &nbsp;{receipt.formula_expr}
        </div>

        <table className="proof-inputs">
          <thead>
            <tr>
              <th>{t("proof_operand")}</th>
              <th className="num">{t("proof_value")}</th>
              <th>{t("proof_provenance")}</th>
            </tr>
          </thead>
          <tbody>
            {receipt.inputs.map((i, k) => (
              <tr key={k}>
                <td>{i.name}</td>
                <td className="num mono">{i.value}</td>
                <td className="mono muted">
                  {i.origin === "derived"
                    ? `↳ receipt ${i.derived_from_receipt_id?.slice(0, 12)}…`
                    : i.origin === "constant"
                      ? t("proof_constant")
                      : (i.source_span_id ?? "—")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="proof-sig">
          <label>{t("proof_sig")}</label>
          <code className="sig">{receipt.signature}</code>
        </div>
        <div className="proof-id muted">
          {t("proof_meta", { id: receipt.receipt_id, key: receipt.key_id })}
        </div>
        <button type="button" className="btn-close" onClick={onClose}>
          {t("close")}
        </button>
      </div>
    </div>
  );
}
