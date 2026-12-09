"use client";

import { usePrefs } from "./Prefs";

export function BackupNotice({ onAck }: { onAck: () => void }) {
  const { t } = usePrefs();
  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="backup-title">
      <div className="card">
        <h2 id="backup-title">{t("backupTitle")}</h2>
        <p>{t("backupBody")}</p>
        <button className="primary" onClick={onAck}>{t("backupAck")}</button>
      </div>
    </div>
  );
}
