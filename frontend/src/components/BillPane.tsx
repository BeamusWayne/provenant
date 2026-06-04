import type { CaseFile, Cell } from "../types";

function CellValue({ cell }: { cell: Cell }) {
  const low = cell.value === null || cell.confidence < 1;
  return (
    <span className={low ? "cell-low" : undefined} title={low ? "low-confidence extraction" : undefined}>
      {cell.raw || "—"}
      {low && <span className="warn"> ⚠</span>}
    </span>
  );
}

// The left half of the cockpit: the bill itself. Lines referenced by the
// hovered finding light up, giving the source-span link between a finding and
// the cells it came from.
export function BillPane({
  casefile,
  highlight,
  providerName,
}: {
  casefile: CaseFile | null;
  highlight: string[];
  providerName: string;
}) {
  if (!casefile) return <div className="bill-pane bill-empty">Extracting bill…</div>;
  return (
    <div className="bill-pane">
      <div className="bill-head">
        <div className="bill-provider">{providerName}</div>
        <div className="bill-meta">
          {casefile.doc_type} · {casefile.currency} · {casefile.line_items.length} lines
        </div>
      </div>
      <table className="bill-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Code</th>
            <th>Description</th>
            <th className="num">Qty</th>
            <th className="num">Unit</th>
            <th className="num">Amount</th>
          </tr>
        </thead>
        <tbody>
          {casefile.line_items.map((li) => (
            <tr key={li.line_id} className={highlight.includes(li.line_id) ? "row-highlight" : undefined}>
              <td className="muted">{li.line_id}</td>
              <td className="mono">{li.code ?? "—"}</td>
              <td>{li.description}</td>
              <td className="num"><CellValue cell={li.qty} /></td>
              <td className="num"><CellValue cell={li.unit_price} /></td>
              <td className="num"><CellValue cell={li.amount} /></td>
            </tr>
          ))}
        </tbody>
        {casefile.total && (
          <tfoot>
            <tr>
              <td colSpan={5} className="num bold">Total</td>
              <td className="num bold">{casefile.total.raw}</td>
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  );
}
