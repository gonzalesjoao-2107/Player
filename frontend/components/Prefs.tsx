"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { type Key, type Lang, t as translate } from "@/lib/i18n";
import type { Theme } from "@/lib/theme";
import { loadLang, loadTheme, saveLang, saveTheme } from "@/lib/storage";

type Ctx = {
  lang: Lang;
  theme: Theme;
  setLang: (l: Lang) => void;
  setTheme: (t: Theme) => void;
  t: (k: Key) => string;
};

const PrefsContext = createContext<Ctx | null>(null);

export function PrefsProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("pt");
  const [theme, setThemeState] = useState<Theme>("light");

  useEffect(() => {
    setLangState(loadLang());
    setThemeState(loadTheme(window.matchMedia("(prefers-color-scheme: dark)").matches));
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
  }, [theme, lang]);

  const value: Ctx = {
    lang,
    theme,
    setLang: (l) => {
      setLangState(l);
      saveLang(l);
    },
    setTheme: (th) => {
      setThemeState(th);
      saveTheme(th);
    },
    t: (k) => translate(lang, k),
  };
  return <PrefsContext.Provider value={value}>{children}</PrefsContext.Provider>;
}

export function usePrefs(): Ctx {
  const c = useContext(PrefsContext);
  if (!c) throw new Error("PrefsProvider ausente");
  return c;
}
