import { fmtStatus } from "../i18n/dict";
import { useI18n } from "../i18n/i18n";

export function StatusBadge({ status }: { status: string }) {
  const { lang } = useI18n();
  return <span className={`status-badge status-${status}`}>{fmtStatus(status, lang)}</span>;
}
