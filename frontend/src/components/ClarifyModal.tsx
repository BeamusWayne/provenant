import { useState } from "react";

import type { ClarifyRequest } from "../types";

// The clarify gate: a low-confidence cell stops the agent and asks, rather than
// guessing a number.
export function ClarifyModal({
  request,
  onSubmit,
  busy,
}: {
  request: ClarifyRequest;
  onSubmit: (value: string) => void;
  busy: boolean;
}) {
  const [value, setValue] = useState("");
  return (
    <div className="modal-backdrop">
      <div className="modal clarify">
        <h3>⏸ Quick check before we continue</h3>
        <p className="clarify-q">{request.question}</p>
        <div className="clarify-raw">
          read as <code>{request.raw}</code> at <span className="muted">{request.locator}</span>
        </div>
        <input
          className="clarify-input"
          value={value}
          autoFocus
          placeholder="correct value, e.g. 2"
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && value && !busy && onSubmit(value)}
        />
        <button type="button" disabled={!value || busy} onClick={() => onSubmit(value)}>
          Confirm &amp; continue
        </button>
      </div>
    </div>
  );
}
