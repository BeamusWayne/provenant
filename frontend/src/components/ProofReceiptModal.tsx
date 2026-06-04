import type { Receipt } from "../types";

// The money shot: tap any figure and see the exact source spans, the
// deterministic formula, and the signed hash proving the math was *run*.
export function ProofReceiptModal({ receipt, onClose }: { receipt: Receipt; onClose: () => void }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal proof-card" onClick={(e) => e.stopPropagation()}>
        <header className="proof-header">
          <h3>Proof Receipt</h3>
          <span className={receipt.verified ? "verified-badge" : "broken-badge"}>
            {receipt.verified ? "✓ signature valid" : "✗ INVALID"}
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
              <th>operand</th>
              <th className="num">value</th>
              <th>provenance</th>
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
                      ? "constant"
                      : (i.source_span_id ?? "—")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="proof-sig">
          <label>HMAC-SHA256 signature</label>
          <code className="sig">{receipt.signature}</code>
        </div>
        <div className="proof-id muted">
          receipt {receipt.receipt_id} · signed by key {receipt.key_id}
        </div>
        <button type="button" className="btn-close" onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  );
}
