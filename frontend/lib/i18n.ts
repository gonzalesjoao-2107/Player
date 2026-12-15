export type Lang = "pt" | "en";
export const LANG_KEY = "moderniza.lang";

const dict = {
  pt: {
    appName: "Moderniza.AI",
    loginTitle: "Entrar na plataforma",
    username: "Usuário",
    password: "Senha",
    signIn: "Entrar",
    signOut: "Sair",
    invalidCredentials: "Usuário ou senha inválidos.",
    genericError: "Não foi possível concluir. Tente de novo.",
    welcome: "Você entrou como",
    role_tech_lead: "Tech Lead",
    role_architect: "Arquiteto",
    role_manager: "Gestor",
    backupTitle: "Atenção: o backup não é automático",
    backupBody:
      "A plataforma não faz backup sozinha. Cabe à equipe copiar o banco de dados e os arquivos de projeto de tempos em tempos.",
    backupAck: "Entendi",
    backupLink: "Aviso de backup",
    language: "Idioma",
    theme: "Tema",
    themeLight: "Claro",
    themeDark: "Escuro",
    loading: "Carregando…",
  },
  en: {
    appName: "Moderniza.AI",
    loginTitle: "Sign in to the platform",
    username: "Username",
    password: "Password",
    signIn: "Sign in",
    signOut: "Sign out",
    invalidCredentials: "Invalid username or password.",
    genericError: "Could not complete the request. Try again.",
    welcome: "You are signed in as",
    role_tech_lead: "Tech Lead",
    role_architect: "Architect",
    role_manager: "Manager",
    backupTitle: "Heads up: backup is not automatic",
    backupBody:
      "The platform does not back itself up. The team must copy the database and the project files from time to time.",
    backupAck: "Got it",
    backupLink: "Backup notice",
    language: "Language",
    theme: "Theme",
    themeLight: "Light",
    themeDark: "Dark",
    loading: "Loading…",
  },
} as const;

export type Key = keyof (typeof dict)["pt"];

export function parseLang(raw: string | null | undefined): Lang {
  return raw === "en" || raw === "pt" ? raw : "pt";
}

export function t(lang: Lang, key: Key): string {
  return dict[lang][key];
}

export function roleLabel(lang: Lang, role: string): string {
  const key = `role_${role}` as Key;
  return key in dict.pt ? t(lang, key) : role;
}
