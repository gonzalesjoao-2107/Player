"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, type Me } from "@/lib/api";
import {
  discovery, statusLabels, type Artifact, type ArtifactName, type Consumer, type NewProject, type Project, type Size,
} from "@/lib/discovery";
import { errorMessage, translate, type Translate } from "@/lib/settings";
import { usePrefs } from "./Prefs";

const names: ArtifactName[] = ["ARQUITETURA.md", "HISTORIAS.md"];
const SIZES: Record<string, Size> = { pequeno: "pequeno", medio: "medio", médio: "medio", grande: "grande" };
const SIZE_LABEL: Record<Size, string> = { pequeno: "pequeno", medio: "médio", grande: "grande" };

// "nome | porte | nota": o porte (pequeno, médio ou grande) é opcional; qualquer outro segundo campo é nota.
export function parseConsumer(line: string): Consumer | null {
  const [name, ...rest] = line.split("|");
  const size = SIZES[(rest[0] ?? "").trim().toLowerCase()];
  const note = (size ? rest.slice(1) : rest).join("|").trim().slice(0, 300);
  return name.trim() ? { name: name.trim().slice(0, 120), note, ...(size ? { size } : {}) } : null;
}

const formatConsumer = (c: Consumer) => [c.name, c.size ? SIZE_LABEL[c.size] : "", c.note].filter(Boolean).join(" | ");
const PROFILER_SQL = `SELECT
    ApplicationName, HostName, LoginName, DatabaseName,
    LEFT(CAST(TextData AS NVARCHAR(MAX)), 500) AS ComandoResumido,
    COUNT(*) AS QtdExecucoes
FROM fn_trace_gettable('C:\\Caminho\\SeuArquivo.trc', DEFAULT)
WHERE TextData IS NOT NULL
GROUP BY ApplicationName, HostName, LoginName, DatabaseName, LEFT(CAST(TextData AS NVARCHAR(MAX)), 500)
ORDER BY QtdExecucoes DESC;`;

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
    {(lead || p.consumers.length > 0 || p.evidence) && <Evidence key={JSON.stringify(p.consumers) + ":" + p.evidence_period}
      project={p} tr={tr} lead={lead && p.status !== "discovering"} busy={busy} act={act} csrf={csrf} />}
    {canRun && <button type="button" className="primary" disabled={busy}
      onClick={() => act(() => discovery.run(p.id, csrf))}>{tr("Rodar a Descoberta", "Run Discovery")}</button>}
    {d && <Summary d={d} tr={tr} />}
    {p.strategy?.offered && p.status === "discovered" && <Strategy
      key={`${p.strategy.choice}:${p.strategy.reason}:${p.strategy.at}`} project={p} me={me} tr={tr}
      approver={approver} busy={busy} act={act} />}
    {p.artifacts.length > 0 && <Documents project={p} tr={tr} edit={approver} csrf={csrf} setError={setError} />}
    {approver && p.status === "discovered" && <div className="history">
      <label>{tr("Comentário para rejeitar a Descoberta", "Comment to reject Discovery")}
        <textarea value={comment} onChange={(e) => setComment(e.target.value)} rows={3} maxLength={5000} /></label>
      <button type="button" className="secondary" disabled={busy || !comment.trim()}
        onClick={() => act(async () => { const next = await discovery.reject(p.id, comment.trim(), csrf); setComment(""); return next; })}>
        {tr("Rejeitar e rodar de novo", "Reject and run again")}</button></div>}
  </div>;
}

function Evidence({ project: p, tr, lead, busy, act, csrf }: {
  project: Project; tr: Translate; lead: boolean; busy: boolean; csrf: string;
  act: (work: () => Promise<Project>) => Promise<void>;
}) {
  const [text, setText] = useState(p.consumers.map(formatConsumer).join("\n"));
  const [period, setPeriod] = useState(p.evidence_period);
  const [file, setFile] = useState<File>();
  const parse = () => text.split("\n").map((line) => line.trim()).filter(Boolean)
    .map(parseConsumer).filter((c): c is Consumer => c !== null).slice(0, 100);
  return <section className="history" aria-label={tr("Consumidores e evidências", "Consumers and evidence")}>
    <h3>{tr("Consumidores e evidências", "Consumers and evidence")}</h3>
    <label>{tr("Consumidores que você conhece (um por linha: nome | porte | nota; porte pequeno, médio ou grande e nota são opcionais)", "Consumers you know (one per line: name | size | note; size small, medium or large and note are optional)")}
      <textarea value={text} rows={4} readOnly={!lead} onChange={(e) => setText(e.target.value)} /></label>
    <label>{tr("Período da captura (opcional)", "Capture period (optional)")}
      <input value={period} maxLength={200} readOnly={!lead} onChange={(e) => setPeriod(e.target.value)} /></label>
    {lead && <div className="actions"><button type="button" className="secondary" disabled={busy}
      onClick={() => act(() => discovery.inputs(p.id, parse(), period.trim(), csrf))}>
      {tr("Salvar consumidores", "Save consumers")}</button></div>}
    {p.evidence && <p>{tr("Evidência do SQL Profiler", "SQL Profiler evidence")}: {tr("versão", "version")} {p.evidence.version} · {p.evidence.rows} {tr("linhas", "rows")} · {p.evidence.consumers} {tr("consumidores", "consumers")}</p>}
    {lead && <div className="pair">
      <label>{tr("CSV do SQL Profiler", "SQL Profiler CSV")}
        <input type="file" accept=".csv,text/csv" onChange={(e) => setFile(e.target.files?.[0])} /></label>
      <button type="button" className="primary" disabled={busy || !file}
        onClick={() => file && act(() => discovery.evidence(p.id, file, csrf))}>{tr("Enviar CSV", "Send CSV")}</button></div>}
    <details><summary>{tr("Como capturar e exportar o SQL Profiler", "How to capture and export SQL Profiler")}</summary>
      <ol>
        <li>{tr("Capture só o necessário: ApplicationName, HostName, LoginName, DatabaseName e TextData. Filtre o ApplicationName para excluir ruído, como o SQL Server Management Studio e o SQLAgent.",
          "Capture only what is needed: ApplicationName, HostName, LoginName, DatabaseName and TextData. Filter ApplicationName to drop noise such as SQL Server Management Studio and SQLAgent.")}</li>
        <li>{tr("Converta o .trc em CSV pelo próprio SQL Server, agrupando as chamadas repetidas:", "Convert the .trc to CSV in SQL Server itself, grouping repeated calls:")}
          <pre>{PROFILER_SQL}</pre></li>
        <li>{tr("Salve a grade como CSV (botão direito, Save Results As...) e envie aqui. A plataforma mascara valores pessoais e não guarda o arquivo.",
          "Save the grid as CSV (right click, Save Results As...) and send it here. The platform masks personal values and does not keep the file.")}</li>
      </ol></details>
  </section>;
}

const ROLE_LABEL: Record<string, [string, string]> = { tech_lead: ["Tech Lead", "Tech Lead"], architect: ["Arquiteto", "Architect"] };

function Strategy({ project: p, me, tr, approver, busy, act }: {
  project: Project; me: Me; tr: Translate; approver: boolean; busy: boolean;
  act: (work: () => Promise<Project>) => Promise<void>;
}) {
  const s = p.strategy;
  const [choice, setChoice] = useState<"keep" | "migrate">(s.choice ?? "keep");
  const [reason, setReason] = useState(s.reason);
  const mine = s.confirmations[me.role as "tech_lead" | "architect"];
  return <section className="history" aria-label={tr("Estratégia do banco", "Database strategy")}>
    <h3>{tr("Estratégia do banco", "Database strategy")}</h3>
    <p>{s.apps} {tr("aplicações usam o banco (limite", "applications use the database (limit")} {s.limit}). {tr(
      "Mantenha o banco e migre depois, ou migre o banco e priorize as aplicações satélites.",
      "Keep the database and migrate later, or migrate the database and prioritise the satellite applications.")}</p>
    <fieldset disabled={!approver || busy}>
      <label className="choice"><input type="radio" name="db-choice" checked={choice === "keep"} onChange={() => setChoice("keep")} />
        {tr("Manter o banco", "Keep the database")}</label>
      <label className="choice"><input type="radio" name="db-choice" checked={choice === "migrate"} onChange={() => setChoice("migrate")} />
        {tr("Migrar o banco", "Migrate the database")}</label>
      <label>{tr("Justificativa", "Reason")}
        <textarea value={reason} rows={3} maxLength={1000} onChange={(e) => setReason(e.target.value)} /></label>
    </fieldset>
    {approver && <div className="actions"><button type="button" className="primary" disabled={busy || !reason.trim()}
      onClick={() => act(() => discovery.strategy(p.id, choice, reason.trim(), me.csrf_token))}>
      {tr("Registrar a escolha", "Record the choice")}</button></div>}
    {s.choice && <>
      <p>{tr("Escolha registrada", "Recorded choice")}: {s.choice === "keep" ? tr("manter o banco", "keep the database") : tr("migrar o banco", "migrate the database")}
        {" "}({s.author})</p>
      <ul>{(["tech_lead", "architect"] as const).map((role) => <li key={role}>{tr(...ROLE_LABEL[role])}: {s.confirmations[role]
        ? `${tr("confirmou", "confirmed")} (${s.confirmations[role]!.by})` : tr("pendente", "pending")}</li>)}</ul>
      {approver && !mine && <button type="button" className="secondary" disabled={busy}
        onClick={() => act(() => discovery.confirm(p.id, me.csrf_token))}>{tr("Confirmar a escolha", "Confirm the choice")}</button>}
    </>}
  </section>;
}

function Summary({ d, tr }: { d: NonNullable<Project["discovery"]>; tr: Translate }) {
  const stopped = d.stop_reason && errorMessage(new ApiError(0, d.stop_reason), tr);
  return <section className="probe" aria-label={tr("Resumo da rodada", "Round summary")}>
    <p>{tr("Rodada", "Round")} {d.round} · {d.usage.calls} {tr("chamadas", "calls")} · {d.usage.input_tokens + d.usage.output_tokens} tokens
      · {d.usage.cost_brl ? "R$ " + Number(d.usage.cost_brl).toFixed(2) : tr("custo sem preço configurado", "cost without a configured price")}</p>
    {d.rules_total !== null && <p>{tr("Regras com história", "Rules with a story")}: {d.rules_linked}/{d.rules_total}</p>}
    {!!d.consumers_total && <p>{tr("Consumidores informados no mapa", "Informed consumers in the map")}: {d.consumers_in_map}/{d.consumers_total}</p>}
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
  const registry = project.strategy?.registry_version;
  const tabs: ArtifactName[] = [...names, ...(project.evidence ? ["EVIDENCIAS.md" as const] : []),
    ...(registry ? ["BANCOS-MANTIDOS.md" as const] : [])];
  const readOnly = name === "EVIDENCIAS.md" || name === "BANCOS-MANTIDOS.md";
  const [doc, setDoc] = useState<Artifact>();
  const [versions, setVersions] = useState<{ version: number; author: string }[]>([]);
  const [text, setText] = useState("");
  const [saved, setSaved] = useState(false);
  const version = name === "EVIDENCIAS.md" ? project.evidence?.version : name === "BANCOS-MANTIDOS.md" ? registry
    : project.artifacts.find((a) => a.name === name)?.version;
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
      {tabs.map((n) => <button key={n} type="button" aria-pressed={n === name} onClick={() => setName(n)}>{n}</button>)}</div>
      <label>{tr("Versão", "Version")}
        <select value={doc?.version ?? ""} onChange={(e) => load(Number(e.target.value))}>
          {versions.map((v) => <option key={v.version} value={v.version}>{v.version} · {v.author}</option>)}</select></label></div>
    <textarea aria-label={name} value={text} rows={18} readOnly={!edit || readOnly || doc?.version !== latest}
      onChange={(e) => { setText(e.target.value); setSaved(false); }} style={{ width: "100%", fontFamily: "monospace" }} />
    <div className="space-between actions"><div role="status">{saved && <b className="success">{tr("Nova versão salva", "New version saved")}</b>}</div>
      {edit && !readOnly && <button type="button" className="primary" disabled={!doc || doc.version !== latest || text === doc.content} onClick={save}>
        {tr("Salvar nova versão", "Save new version")}</button>}</div>
  </section>;
}
