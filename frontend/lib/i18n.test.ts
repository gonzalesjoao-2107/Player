import { describe, expect, it } from "vitest";
import { parseLang, roleLabel, t } from "./i18n";
import { parseTheme } from "./theme";
import { loadLang, loadTheme, saveLang, saveTheme } from "./storage";

function fakeStore(initial: Record<string, string> = {}) {
  const m = new Map(Object.entries(initial));
  return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => void m.set(k, v) };
}

describe("idioma (E01-REQ-05)", () => {
  it("troca os textos entre PT e EN", () => {
    expect(t("pt", "signIn")).toBe("Entrar");
    expect(t("en", "signIn")).toBe("Sign in");
    expect(roleLabel("en", "manager")).toBe("Manager");
  });
  it("persiste a escolha entre recargas", () => {
    const s = fakeStore();
    saveLang("en", s);
    expect(loadLang(s)).toBe("en");
  });
  it("valor salvo inválido ou ausente volta ao PT", () => {
    expect(parseLang("fr")).toBe("pt");
    expect(loadLang(fakeStore({ "moderniza.lang": "xx" }))).toBe("pt");
    expect(loadLang(null)).toBe("pt");
  });
  it("PT e EN têm as mesmas chaves", () => {
    for (const k of ["welcome", "backupBody", "invalidCredentials"] as const) {
      expect(t("pt", k)).not.toBe("");
      expect(t("en", k)).not.toBe("");
    }
  });
});

describe("tema (E01-REQ-06)", () => {
  it("persiste a escolha entre recargas", () => {
    const s = fakeStore();
    saveTheme("dark", s);
    expect(loadTheme(false, s)).toBe("dark");
    saveTheme("light", s);
    expect(loadTheme(true, s)).toBe("light");
  });
  it("valor salvo inválido segue o tema do sistema", () => {
    expect(parseTheme("roxo", true)).toBe("dark");
    expect(parseTheme(null, false)).toBe("light");
    expect(loadTheme(true, fakeStore({ "moderniza.theme": "??" }))).toBe("dark");
  });
});
