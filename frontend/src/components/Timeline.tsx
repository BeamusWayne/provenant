import { fmtEvent } from "../i18n/dict";
import { useI18n } from "../i18n/i18n";
import type { TimelineEvent } from "../types";

const ICON: Record<string, string> = {
  ok: "●",
  blocked: "⛔",
  finding: "⚑",
  interrupt: "⏸",
  resolved: "✓",
  pii: "🛡",
  completed: "✓",
  declined: "—",
  halted: "⛔",
  failed: "✕",
};

// The agent showing its work: the plan and tool-calls unfold here as they stream.
export function Timeline({ events }: { events: TimelineEvent[] }) {
  const { lang } = useI18n();
  return (
    <ol className="timeline">
      {events.map((e) => (
        <li key={e.seq} className={`tl tl-${e.kind}`}>
          <span className="tl-icon">{ICON[e.kind] ?? "·"}</span>
          <span className="tl-node">{e.node}</span>
          <span className="tl-summary">{fmtEvent(e, lang)}</span>
        </li>
      ))}
    </ol>
  );
}
