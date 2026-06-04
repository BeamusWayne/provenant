import type { GuardrailEvent } from "../types";

// Guardrails as a product surface: when the uploaded bill carries a planted
// injection, the block is shown — not hidden in a log.
export function GuardrailBanner({ events }: { events: GuardrailEvent[] }) {
  const flagged = events.filter((e) => e.hits.length > 0);
  if (flagged.length === 0) return null;
  return (
    <div className="guardrail-banner">
      {flagged.map((e, i) => (
        <div key={i} className={`guardrail-card guardrail-${e.action}`}>
          <strong>
            {e.action === "block" ? "⛔ " : "🛡 "}
            {e.guardrail === "prompt_injection"
              ? "Prompt injection blocked"
              : e.guardrail === "pii_scrub"
                ? "PII redacted before model use"
                : e.guardrail}
          </strong>
          {e.hits.map((h, j) => (
            <div key={j} className="guardrail-hit">
              <span className="owasp">OWASP {h.owasp}</span> {h.detail}
              {h.excerpt && <code className="excerpt">{h.excerpt}</code>}
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
