"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BackupNotice } from "@/components/BackupNotice";
import { PrefsBar } from "@/components/PrefsBar";
import { Settings } from "@/components/Settings";
import { usePrefs } from "@/components/Prefs";
import { ApiError, type Me, api } from "@/lib/api";
import { roleLabel } from "@/lib/i18n";

export default function Home() {
  const { t, lang } = usePrefs();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [showNotice, setShowNotice] = useState(false);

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
      {me.role === "architect" ? <main>
        <div className="card">
          <h1>{me.username}</h1>
          <p>{t("welcome")} <strong>{roleLabel(lang, me.role)}</strong></p>
        </div>
      </main> : <Settings me={me} />}
      <footer>
        <button onClick={() => setShowNotice(true)}>{t("backupLink")}</button>
      </footer>
      {showNotice && <BackupNotice onAck={ack} />}
    </>
  );
}
