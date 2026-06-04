import { useI18n } from "../i18n/i18n";

// Manual EN ⇄ 中 switch. Choice persists in localStorage.
export function LangToggle() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="lang-toggle" role="group" aria-label={t("a11y_lang")}>
      <button
        type="button"
        className={lang === "en" ? "active" : undefined}
        onClick={() => setLang("en")}
      >
        EN
      </button>
      <button
        type="button"
        className={lang === "zh" ? "active" : undefined}
        onClick={() => setLang("zh")}
      >
        中
      </button>
    </div>
  );
}
