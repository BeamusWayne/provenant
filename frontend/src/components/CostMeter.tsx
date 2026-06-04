import type { Cost } from "../types";

// The cost meter is a trust widget: the user can see, live, that the agent runs
// under a hard budget (OWASP LLM10) — not an open-ended token bill.
export function CostMeter({ cost }: { cost: Cost }) {
  const spent = cost.spent_usd ?? "0";
  const max = cost.max_cost_usd ?? "?";
  const fraction = Math.min(1, cost.fraction_used ?? 0);
  return (
    <div className="cost-meter" title={`${cost.calls ?? 0} model calls · ${cost.spent_tokens ?? 0} tokens`}>
      <div className="cost-meter-label">
        cost ${Number(spent).toFixed(4)} <span className="muted">/ ${max}</span>
      </div>
      <div className="cost-meter-bar">
        <div className="cost-meter-fill" style={{ width: `${fraction * 100}%` }} />
      </div>
    </div>
  );
}
