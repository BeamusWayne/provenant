import { useState } from "react";

import { fmtClarify } from "../i18n/dict";
import { useI18n } from "../i18n/i18n";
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
  const { t, lang } = useI18n();
  const [value, setValue] = useState("");
  return (
    <div className="modal-backdrop">
      <div className="modal clarify" role="dialog" aria-modal="true" aria-labelledby="clarify-title">
        <h3 id="clarify-title">{t("clarify_title")}</h3>
        <p className="clarify-q">{fmtClarify(request, lang)}</p>
        <div className="clarify-raw">
          {t("clarify_read_as", { raw: request.raw, locator: request.locator })}
        </div>
        <input
          className="clarify-input"
          value={value}
          autoFocus
          placeholder={t("clarify_placeholder")}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && value && !busy && onSubmit(value)}
        />
        <button type="button" disabled={!value || busy} onClick={() => onSubmit(value)}>
          {t("clarify_confirm")}
        </button>
      </div>
    </div>
  );
}
