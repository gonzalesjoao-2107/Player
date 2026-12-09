import { LANG_KEY, type Lang, parseLang } from "./i18n";
import { THEME_KEY, type Theme, parseTheme } from "./theme";

type Store = Pick<Storage, "getItem" | "setItem">;

function safe(): Store | null {
  try {
    return typeof localStorage === "undefined" ? null : localStorage;
  } catch {
    return null;
  }
}

export function loadLang(store: Store | null = safe()): Lang {
  return parseLang(store?.getItem(LANG_KEY));
}
export function saveLang(lang: Lang, store: Store | null = safe()): void {
  store?.setItem(LANG_KEY, lang);
}
export function loadTheme(systemDark: boolean, store: Store | null = safe()): Theme {
  return parseTheme(store?.getItem(THEME_KEY), systemDark);
}
export function saveTheme(theme: Theme, store: Store | null = safe()): void {
  store?.setItem(THEME_KEY, theme);
}
