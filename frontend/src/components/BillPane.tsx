import { useI18n } from "../i18n/i18n";
import type { CaseFile, Cell } from "../types";

function CellValue({ cell, lowTitle }: { cell: Cell; lowTitle: string }) {
  const low = cell.value === null || cell.confidence < 1;
  return (
    <span className={low ? "cell-low" : undefined} title={low ? lowTitle : undefined}>
      {cell.raw || "—"}
      {low && <span className="warn"> ⚠</span>}
    </span>
  );
}

// The left half of the cockpit: the bill itself. Lines referenced by the hovered
// finding light up, giving the source-span link between a finding and its cells.
export function BillPane({
  casefile,
  highlight,
  providerName,
}: {
  casefile: CaseFile | null;
  highlight: string[];
  providerName: string;
}) {
  const { t } = useI18n();
  if (!casefile) return <div className="bill-pane bill-empty">{t("bill_extracting")}</div>;
  const lowTitle = t("cell_low_title");
  return (
    <div className="bill-pane">
      <div className="bill-head">
        <div className="bill-provider">{providerName}</div>
        <div className="bill-meta">
          {casefile.doc_type} · {casefile.currency} · {t("bill_lines", { n: casefile.line_items.length })}
        </div>
      </div>
      <table className="bill-table">
        <thead>
          <tr>
            <th>{t("col_num")}</th>
            <th>{t("col_code")}</th>
            <th>{t("col_desc")}</th>
            <th className="num">{t("col_qty")}</th>
            <th className="num">{t("col_unit")}</th>
            <th className="num">{t("col_amount")}</th>
          </tr>
        </thead>
        <tbody>
          {casefile.line_items.map((li) => (
            <tr key={li.line_id} className={highlight.includes(li.line_id) ? "row-highlight" : undefined}>
              <td className="muted">{li.line_id}</td>
              <td className="mono">{li.code ?? "—"}</td>
              <td>{li.description}</td>
              <td className="num"><CellValue cell={li.qty} lowTitle={lowTitle} /></td>
              <td className="num"><CellValue cell={li.unit_price} lowTitle={lowTitle} /></td>
              <td className="num"><CellValue cell={li.amount} lowTitle={lowTitle} /></td>
            </tr>
          ))}
        </tbody>
        {casefile.total && (
          <tfoot>
            <tr>
              <td colSpan={5} className="num bold">{t("col_total")}</td>
              <td className="num bold">{casefile.total.raw}</td>
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  );
}
