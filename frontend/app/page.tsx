"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BackupNotice } from "@/components/BackupNotice";
import { PrefsBar } from "@/components/PrefsBar";
import { Discovery } from "@/components/Discovery";
import { Settings } from "@/components/Settings";
import { usePrefs } from "@/components/Prefs";
import { ApiError, type Me, api } from "@/lib/api";
import { roleLabel } from "@/lib/i18n";
import { translate } from "@/lib/settings";

export default function Home() {
  const { t, lang } = usePrefs();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [showNotice, setShowNotice] = useState(false);
  const [view, setView] = useState<"projects" | "settings">("projects");
  const tr = translate(lang);

  useEffect(() => {
    api
      .me()
      .then((m) => {
        setMe(m);
        setShowNotice(m.backup_notice_pending);
      })
      .catch((e) => {
        if (e instanceof ApiError && e.status === 401) router.replace("/login");
      });
  }, [router]);

  if (!me) return <main>{t("loading")}</main>;

  async function ack() {
    try {
      await api.ackBackup(me!.csrf_token);
      setShowNotice(false);
    } catch {
      // aceite não gravado: o aviso continua e reaparece no próximo login
    }
  }

  async function signOut() {
    await api.logout(me!.csrf_token).catch(() => {});
    router.replace("/login");
  }

  return (
    <>
      <header>
        <strong>{t("appName")}</strong>
        <div className="prefs">
          <PrefsBar />
          <button className="signout" onClick={signOut}>{t("signOut")}</button>
        </div>
      </header>
      {me.role !== "architect" && <nav className="views" aria-label={tr("Seções", "Sections")}>
        <button type="button" aria-pressed={view === "projects"} onClick={() => setView("projects")}>{tr("Projetos", "Projects")}</button>
        <button type="button" aria-pressed={view === "settings"} onClick={() => setView("settings")}>{tr("Configurações", "Settings")}</button>
      </nav>}
      {me.role !== "architect" && view === "settings" ? <Settings me={me} /> : <Discovery me={me} />}
      <footer>
        <button onClick={() => setShowNotice(true)}>{t("backupLink")}</button>
      </footer>
      {showNotice && <BackupNotice onAck={ack} />}
    </>
  );
}
