export type Theme = "light" | "dark";
export const THEME_KEY = "moderniza.theme";

export function parseTheme(raw: string | null | undefined, systemDark: boolean): Theme {
  if (raw === "light" || raw === "dark") return raw;
  return systemDark ? "dark" : "light";
}
