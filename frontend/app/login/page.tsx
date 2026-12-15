"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { PrefsBar } from "@/components/PrefsBar";
import { usePrefs } from "@/components/Prefs";
import { ApiError, api } from "@/lib/api";

export default function LoginPage() {
  const { t } = usePrefs();
  const router = useRouter();
  const [error, setError] = useState<"invalid" | "generic" | null>(null);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setError(null);
    try {
      await api.login(String(f.get("username")), String(f.get("password")));
      router.replace("/");
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? "invalid" : "generic");
    }
  }

  return (
    <>
      <header>
        <strong>{t("appName")}</strong>
        <PrefsBar />
      </header>
      <main>
        <form className="card" onSubmit={submit}>
          <h1>{t("loginTitle")}</h1>
          {error && <p className="err" role="alert">{t(error === "invalid" ? "invalidCredentials" : "genericError")}</p>}
          <label>{t("username")}<input name="username" autoComplete="username" required /></label>
          <label>{t("password")}<input name="password" type="password" autoComplete="current-password" required /></label>
          <button className="primary" type="submit">{t("signIn")}</button>
        </form>
      </main>
    </>
  );
}
