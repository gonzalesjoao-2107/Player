"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, type Me } from "@/lib/api";
import {
  discovery, statusLabels, type Artifact, type ArtifactName, type NewProject, type Project,
} from "@/lib/discovery";
import { errorMessage, translate, type Translate } from "@/lib/settings";
import { usePrefs } from "./Prefs";

const names: ArtifactName[] = ["ARQUITETURA.md", "HISTORIAS.md"];

export function Discovery({ me }: { me: Me }) {
  const { lang } = usePrefs();
  const tr = translate(lang);
  const lead = me.role === "tech_lead";
  const approver = lead || me.role === "architect";
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState<number>();
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const project = projects.find((p) => p.id === selected);

  const refresh = useCallback(() => discovery.list().then(setProjects).catch(setError), []);
  useEffect(() => { refresh(); }, [refresh]);
  // Enquanto a Descoberta roda, o estado é consultado a cada 3 segundos.
  useEffect(() => {
    if (!projects.some((p) => p.status === "discovering")) return;
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, [projects, refresh]);

  async function act(work: () => Promise<Project>) {
    setBusy(true);
    setError(null);
    try {
      const next = await work();
      setProjects((all) => all.some((p) => p.id === next.id) ? all.map((p) => p.id === next.id ? next : p) : [next, ...all]);
      setSelected(next.id);
    } catch (e) {
      setError(e);
      refresh();
    } finally {
      setBusy(false);
    }
  }

  return <main className="workspace">
    <div className="space-between intro"><h1>{tr("Projetos", "Projects")}</h1>
      <span>{me.username}</span></div>
    <div className="config-layout">
      <nav aria-label={tr("Projetos", "Projects")}>
        {projects.map((p) => <button key={p.id} type="button" aria-current={p.id === selected ? "page" : undefined}
          onClick={() => { setSelected(p.id); setError(null); }}>{p.name}
          <small>{tr(...(statusLabels[p.status] ?? [p.status, p.status]))}</small></button>)}
        {lead && <button type="button" className="secondary" onClick={() => setSelected(undefined)}>
          {tr("Novo projeto", "New project")}</button>}
      </nav>
      <div>
        {!!error && <p className="message err" role="alert">{errorMessage(error, tr)}</p>}
        {project ? <ProjectView key={project.id} project={project} me={me} tr={tr} busy={busy}
          lead={lead} approver={approver} act={act} setError={setError} />
          : lead ? <NewProjectForm tr={tr} busy={busy} onCreate={(body) => act(() => discovery.create(body, me.csrf_token))} />
            : <p>{tr("Selecione um projeto.", "Select a project.")}</p>}
      </div>
    </div>
  </main>;
}

function NewProjectForm({ tr, busy, onCreate }: { tr: Translate; busy: boolean; onCreate: (b: NewProject) => void }) {
  const [kind, setKind] = useState<"git" | "zip">("git");
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const f = new FormData(event.currentTarget);
    const text = (k: string) => String(f.get(k) ?? "").trim();
    const tps = text("tps");
    const volumetry = tps || text("records") || text("growth") || text("patterns")
      ? { transactions_per_second: tps ? Number(tps) : undefined, records: text("records"),
        growth: text("growth"), query_patterns: text("patterns") } : undefined;
    onCreate({ name: text("name"), source_kind: kind, repo_url: kind === "git" ? text("repo_url") : "",
      branch: kind === "git" ? text("branch") : "", token: kind === "git" && text("token") ? text("token") : undefined,
      volumetry });
  }
  return <form className="settings-panel" onSubmit={submit}>
    <h2>{tr("Novo projeto", "New project")}</h2>
    <fieldset disabled={busy}>
      <label>{tr("Nome", "Name")}<input name="name" required maxLength={120} /></label>
      <label>{tr("Origem do legado", "Legacy source")}
        <select value={kind} onChange={(e) => setKind(e.target.value as "git" | "zip")}>
          <option value="git">{tr("Repositório Git", "Git repository")}</option><option value="zip">.zip</option></select></label>
      {kind === "git" && <>
        <label>{tr("URL do repositório (https)", "Repository URL (https)")}
          <input name="repo_url" required placeholder="https://github.com/org/legado" /></label>
        <div className="pair">
          <label>Branch<input name="branch" placeholder="main" /></label>
          <label>{tr("Token somente leitura (opcional)", "Read-only token (optional)")}
            <input name="token" type="password" autoComplete="off" /></label></div></>}
      <h3>{tr("Volumetria (opcional)", "Volumetry (optional)")}</h3>
      <label>{tr("Transações por segundo", "Transactions per second")}<input name="tps" type="number" min="0" step="any" /></label>
      <label>{tr("Registros por tabela", "Records per table")}<input name="records" maxLength={2000} /></label>
      <label>{tr("Crescimento", "Growth")}<input name="growth" maxLength={2000} /></label>
      <label>{tr("Padrões de consulta", "Query patterns")}<input name="patterns" maxLength={2000} /></label>
    </fieldset>
    <div className="actions"><button type="submit" className="primary" disabled={busy}>{tr("Criar projeto", "Create project")}</button></div>
  </form>;
}

type ViewProps = {
  project: Project; me: Me; tr: Translate; busy: boolean; lead: boolean; approver: boolean;
  act: (work: () => Promise<Project>) => Promise<void>; setError: (e: unknown) => void;
};

function ProjectView({ project: p, me, tr, busy, lead, approver, act, setError }: ViewProps) {
  const [file, setFile] = useState<File>();
  const [comment, setComment] = useState("");
  const d = p.discovery;
  const csrf = me.csrf_token;
  const canRun = lead && p.source_ready && ["created", "failed", "stopped"].includes(p.status);
  return <div className="settings-panel">
    <div className="space-between"><h2>{p.name}</h2>
      <span className="badge">{tr(...(statusLabels[p.status] ?? [p.status, p.status]))}</span></div>
    <p className="hint">{p.source_kind === "git" ? `${p.repo_url}${p.branch ? "@" + p.branch : ""}` : ".zip"}</p>
    {lead && !p.source_ready && <div className="pair">
      {p.source_kind === "zip" && <label>.zip<input type="file" accept=".zip,application/zip"
        onChange={(e) => setFile(e.target.files?.[0])} /></label>}
      <button type="button" className="primary" disabled={busy || (p.source_kind === "zip" && !file)}
        onClick={() => act(() => discovery.source(p, file, csrf))}>{tr("Ler o legado", "Read the legacy")}</button></div>}
    {canRun && <button type="button" className="primary" disabled={busy}
      onClick={() => act(() => discovery.run(p.id, csrf))}>{tr("Rodar a Descoberta", "Run Discovery")}</button>}
    {d && <Summary d={d} tr={tr} />}
    {p.artifacts.length > 0 && <Documents project={p} tr={tr} edit={approver} csrf={csrf} setError={setError} />}
    {approver && p.status === "discovered" && <div className="history">
      <label>{tr("Comentário para rejeitar a Descoberta", "Comment to reject Discovery")}
        <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3} maxLength={5000} /></label>
      <button type="button" className="secondary" disabled={busy || !comment.trim()}
        onClick={() => act(async () => { const next = await discovery.reject(p.id, comment.trim(), csrf); setComment(""); return next; })}>
        {tr("Rejeitar e rodar de novo", "Reject and run again")}</button></div>}
  </div>;
}

function Summary({ d, tr }: { d: NonNullable<Project["discovery"]>; tr: Translate }) {
  const stopped = d.stop_reason && errorMessage(new ApiError(0, d.stop_reason), tr);
  return <section className="probe" aria-label={tr("Resumo da rodada", "Round summary")}>
    <p>{tr("Rodada", "Round")} {d.round} · {d.usage.calls} {tr("chamadas", "calls")} · {d.usage.input_tokens + d.usage.output_tokens} tokens
      · {d.usage.cost_brl ? "R$ " + Number(d.usage.cost_brl).toFixed(2) : tr("custo sem preço configurado", "cost without a configured price")}</p>
    {d.rules_total !== null && <p>{tr("Regras com história", "Rules with a story")}: {d.rules_linked}/{d.rules_total}</p>}
    {stopped && <p className="message err" role="alert">{stopped}{d.detail?.limits && (d.stop_reason === "limit_cost"
      ? ` (R$ ${Number(d.detail.consumed?.cost_brl ?? 0).toFixed(2)} / R$ ${Number(d.detail.limits.cost_brl).toFixed(2)})`
      : ` (${d.detail.consumed?.tokens} / ${d.detail.limits.tokens} tokens)`)}</p>}
    {d.detail?.over_limit && <p className="message">{tr("O consumo passou do limite do agente na última chamada.",
      "Consumption went past the agent limit on the last call.")}</p>}
    {d.skipped_files.length > 0 && <details><summary>{tr("Arquivos fora do contexto", "Files left out of context")} ({d.skipped_files.length})</summary>
      <ul>{d.skipped_files.slice(0, 50).map((f) => <li key={f}>{f}</li>)}</ul></details>}
  </section>;
}

function Documents({ project, tr, edit, csrf, setError }:
  { project: Project; tr: Translate; edit: boolean; csrf: string; setError: (e: unknown) => void }) {
  const [name, setName] = useState<ArtifactName>("ARQUITETURA.md");
  const [doc, setDoc] = useState<Artifact>();
  const [versions, setVersions] = useState<{ version: number; author: string }[]>([]);
  const [text, setText] = useState("");
  const [saved, setSaved] = useState(false);
  const version = project.artifacts.find((a) => a.name === name)?.version;
  const load = useCallback((v?: number) => Promise.all([discovery.artifact(project.id, name, v), discovery.versions(project.id, name)])
    .then(([a, list]) => { setDoc(a); setText(a.content); setVersions(list); setSaved(false); }).catch(setError),
  [project.id, name, setError]);
  useEffect(() => { load(); }, [load, version]);
  const latest = versions[0]?.version;
  async function save() {
    try { await discovery.edit(project.id, name, text, doc!.version, csrf); await load(); setSaved(true); }
    catch (e) { setError(e); }
  }
  return <section className="history">
    <div className="space-between"><div className="seg" role="group">
      {names.map((n) => <button key={n} type="button" aria-pressed={n === name} onClick={() => setName(n)}>{n}</button>)}</div>
      <label>{tr("Versão", "Version")}
        <select value={doc?.version ?? ""} onChange={(e) => load(Number(e.target.value))}>
          {versions.map((v) => <option key={v.version} value={v.version}>{v.version} · {v.author}</option>)}</select></label></div>
    <textarea aria-label={name} value={text} rows={18} readOnly={!edit || doc?.version !== latest}
      onChange={(e) => { setText(e.target.value); setSaved(false); }} style={{ width: "100%", fontFamily: "monospace" }} />
    <div className="space-between actions"><div role="status">{saved && <b className="success">{tr("Nova versão salva", "New version saved")}</b>}</div>
      {edit && <button type="button" className="primary" disabled={!doc || doc.version !== latest || text === doc.content} onClick={save}>
        {tr("Salvar nova versão", "Save new version")}</button>}</div>
  </section>;
}
