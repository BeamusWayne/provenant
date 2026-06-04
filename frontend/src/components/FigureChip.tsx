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
  if (!figure) return null;

  if (figure.status === "verified") {
    return (
      <button
        type="button"
        className="chip chip-verified"
        title="Click to verify — open the Proof Receipt"
        onClick={() => figure.receipt_id && onOpen?.(figure.receipt_id)}
      >
        <span className="chip-amount">{figure.display}</span>
        <span className="chip-badge">✓ proof</span>
      </button>
    );
  }

  return (
    <span className="chip chip-quarantined" title={figure.reason ?? "cannot verify"}>
      cannot verify
    </span>
  );
}
