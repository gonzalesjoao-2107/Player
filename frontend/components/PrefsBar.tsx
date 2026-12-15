"use client";

import { usePrefs } from "./Prefs";

const BR = (
  <svg className="flag" viewBox="0 0 20 14" aria-hidden="true">
    <rect width="20" height="14" fill="#009b3a" />
    <path d="M10 1.4 18.2 7 10 12.6 1.8 7Z" fill="#fedf00" />
    <circle cx="10" cy="7" r="3.1" fill="#002776" />
  </svg>
);
const US = (
  <svg className="flag" viewBox="0 0 20 14" aria-hidden="true">
    <rect width="20" height="14" fill="#fff" />
    {[0, 2.154, 4.308, 6.462, 8.615, 10.769, 12.923].map((y) => (
      <rect key={y} y={y} width="20" height="1.077" fill="#b22234" />
    ))}
    <rect width="8.5" height="7.54" fill="#3c3b6e" />
  </svg>
);

export function PrefsBar() {
  const { lang, setLang, theme, setTheme, t } = usePrefs();
  return (
    <div className="prefs">
      <div className="seg" role="group" aria-label={t("language")}>
        <button aria-pressed={lang === "en"} onClick={() => setLang("en")}>{US}EN</button>
        <button aria-pressed={lang === "pt"} onClick={() => setLang("pt")}>{BR}PT</button>
      </div>
      <div className="seg" role="group" aria-label={t("theme")}>
        <button aria-pressed={theme === "light"} onClick={() => setTheme("light")}>{t("themeLight")}</button>
        <button aria-pressed={theme === "dark"} onClick={() => setTheme("dark")}>{t("themeDark")}</button>
      </div>
    </div>
  );
}
