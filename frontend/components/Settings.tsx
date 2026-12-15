"use client";

import { useEffect, useState, type FormEvent } from "react";
import type { Me } from "@/lib/api";
import { roleLabel } from "@/lib/i18n";
import {
  agentKeys, errorMessage, labels, settings, translate, type AgentKey, type AgentRevision,
  type Aws, type Catalog, type Configuration, type Probe, type Section, type Translate,
} from "@/lib/settings";
import { usePrefs } from "./Prefs";
import { ParametersForm, parameterValues } from "./ParametersForm";

function values(section: Section, form: FormData) {
  if (section === "parameters") return parameterValues(form);
  const fields = Object.fromEntries(form);
  if (section === "aws") return {...fields, human_approvals: form.has("human_approvals")};
  return {...fields, tools: form.getAll("tools"), region: String(fields.region ?? "").trim() || null,
    temperature: fields.temperature || null, top_p: fields.top_p || null};
}

export function Settings({me}: {me: Me}) {
  const { lang, t } = usePrefs();
  const tr = translate(lang);
  const lead = me.role === "tech_lead";
  const [data, setData] = useState<Configuration>();
  const [section, setSection] = useState<Section>(lead ? "aws" : "parameters");
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<unknown>(null);
  useEffect(() => {
    settings.get().then(setData).catch(setError);
  }, []);
  function select(next: Section) {
    if (section === next || busy) return;
    if (dirty && !window.confirm(tr("Descartar alterações não salvas?", "Discard unsaved changes?"))) return;
    setSection(next);
    setError(null);
    setDirty(false);
    setSaved(false);
  }
  function edit() {
    setDirty(true);
    setSaved(false);
    setError(null);
  }
  const agent = section === "aws" || section === "parameters" ? null : section;
  const row = agent ? data?.agents?.[agent] : section === "aws" ? data?.aws : data?.parameters;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!data || !row || busy) return;
    const body = values(section, new FormData(event.currentTarget));
    setBusy(true);
    setError(null);
    try {
      const revision = await settings.put(section, row.version, body, me.csrf_token);
      if (agent && data.agents) {
        setData({...data, agents: {...data.agents, [agent]: {...data.agents[agent], ...revision}}});
      } else {
        setData({...data, [section]: revision});
      }
      setSaved(true);
      setDirty(false);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }
  function nav(key: Section) {
    const configured = key === "aws" ? data?.aws?.version : key !== "parameters" && data?.agents?.[key].version;
    return <button key={key} type="button" disabled={busy} aria-current={section === key ? "page" : undefined}
      onClick={() => select(key)}>{tr(...labels[key])}
      {key !== "parameters" && <span className={configured ? "dot ready" : "dot"}
        title={configured ? tr("Configurado", "Configured") : tr("Pendente", "Pending")}>
        <span className="sr-only">{configured ? tr("Configurado", "Configured") : tr("Pendente", "Pending")}</span></span>}</button>;
  }
  return <main className="workspace">
    <div className="space-between intro">
      <h1>{tr("Configurações", "Settings")}</h1>
      <span>{me.username} · {roleLabel(lang, me.role)}</span>
    </div>
    <div className="config-layout">
      <nav aria-label={tr("Configurações", "Settings")}>
        <strong>{tr("Plataforma", "Platform")}</strong>
        {lead && nav("aws")}{nav("parameters")}
        {lead && <><strong>{tr("Agentes", "Agents")}</strong>{agentKeys.map(nav)}</>}
      </nav>
      <div>
        {!data && !error && <p>{t("loading")}</p>}
        {data && row && <form className="settings-panel" key={section + row.version}
          onChange={edit} onSubmit={save}>
          <div className="space-between">
            <h2>{tr(...labels[section])}</h2>
            <span className="badge">{dirty ? tr("Não salvo", "Unsaved") : row.version ?
              tr("Versão ", "Version ") + row.version : tr("Padrão inicial","Initial defaults")}</span>
          </div>
          <fieldset disabled={busy}>
            {section === "aws" && <AwsForm value={data.aws?.value} tr={tr} />}
            {section === "parameters" && <ParametersForm value={data.parameters.value} tr={tr} edit={edit} />}
            {agent && data.agents && data.aws && <AgentForm id={agent} row={data.agents[agent]}
              aws={data.aws.value} awsVersion={data.aws.version} dirty={dirty}
              edit={edit} tr={tr} csrf={me.csrf_token} onBusy={setBusy} />}
          </fieldset>
          <div className="space-between actions">
            <div role="status">{saved && <b className="success">{tr("Alterações salvas", "Changes saved")}</b>}
              {!saved && row.author && <span>{tr("Alterado por ", "Updated by ")}{row.author}</span>}</div>
            <button type="submit" className="primary" disabled={busy || (!dirty && !!row.version)}>
              {tr("Salvar alterações", "Save changes")}</button>
          </div>
        </form>}
        {!!error && <p className="message err" role="alert">{errorMessage(error,tr)}</p>}
      </div>
    </div>
  </main>;
}

function AwsForm({value, tr}: {value?: Aws | null; tr: Translate}) {
  return <>
    <p className="hint">{tr("Use um perfil disponível no servidor ou deixe em branco para usar a identidade do ambiente.",
      "Use a profile available on the server or leave it blank for the environment identity.")}</p>
    <div className="pair">
      <label>{tr("Conta AWS de homologação", "Staging AWS account")}
        <input name="account_id" inputMode="numeric" required pattern="[0-9]{12}" maxLength={12}
          placeholder={tr("12 dígitos","12 digits")} defaultValue={value?.account_id} /></label>
      <label>{tr("Região padrão","Default region")}
        <input name="region" required placeholder="us-east-2" defaultValue={value?.region} /></label>
    </div>
    <label>{tr("Perfil AWS (opcional)", "AWS profile (optional)")}
      <input name="profile" autoComplete="off" defaultValue={value?.profile} placeholder="default" /></label>
    <label>{tr("ARN do papel IAM (opcional)", "IAM role ARN (optional)")}
      <input name="role_arn" autoComplete="off" defaultValue={value?.role_arn}
        placeholder="arn:aws:iam::123456789012:role/Moderniza" /></label>
    <p className="message">{tr("Não informe chaves de acesso. O SDK resolve as credenciais no servidor. Salvar não executa o modelo.",
      "Do not enter access keys. The SDK resolves credentials on the server. Saving does not invoke a model.")}</p>
    <h3>{tr("Execução e revisão", "Execution and review")}</h3>
    <label>{tr("Máximo de ciclos de correção por etapa", "Maximum correction cycles per stage")}
      <input name="max_cycles" type="number" required min="1" max="100" defaultValue={value?.max_cycles ?? 3} /></label>
    <label className="check"><input type="checkbox" name="human_approvals" defaultChecked={value?.human_approvals ?? true}/>
      {tr("Solicitar revisões humanas adicionais entre etapas","Request additional human reviews between stages")}</label>
    <small>{tr("As aprovações obrigatórias e a confirmação do deploy permanecem ativas.",
      "Required approvals and deployment confirmation remain in effect.")}</small>
  </>;
}

type AgentProps = {
  id: AgentKey; row: AgentRevision; aws: Aws | null; awsVersion: number;
  tr: Translate; dirty: boolean; edit: () => void; csrf: string; onBusy: (busy: boolean) => void;
};

function AgentForm({id, row, aws, awsVersion, tr, dirty, edit, csrf, onBusy}: AgentProps) {
  const {defaults, value} = row;
  const [prompt, setPrompt] = useState(value?.system_prompt ?? defaults.system_prompt);
  const [region, setRegion] = useState(value?.region ?? "");
  const [model, setModel] = useState(value?.model_id ?? "");
  const [catalog, setCatalog] = useState<Catalog>();
  const [loading, setLoading] = useState(false);
  const [probing, setProbing] = useState(false);
  const [probe, setProbe] = useState<Probe>();
  const [error, setError] = useState<unknown>(null);
  async function list() {
    setLoading(true);
    setError(null);
    try { setCatalog(await settings.models(awsVersion, region.trim())); }
    catch (e) { setError(e); }
    finally { setLoading(false); }
  }
  async function test() {
    if (!window.confirm(tr("Enviar apenas “Responda apenas OK” ao Bedrock? O teste usa até 16 tokens de saída e pode gerar cobrança.",
      "Send only “Responda apenas OK” to Bedrock? The test uses up to 16 output tokens and may incur a charge."))) return;
    setError(null);
    onBusy(true);
    setProbing(true);
    setProbe(undefined);
    try { setProbe(await settings.probe(id, row.version, awsVersion, csrf)); }
    catch (e) { setError(e); }
    finally { onBusy(false); setProbing(false); }
  }
  const direct = catalog?.models.filter(m => m.direct);
  return <>
    <p className="hint">{tr("Ajuste o modelo, as instruções e os limites deste agente.",
      "Configure the model, instructions and limits for this agent.")}</p>
    <div className="pair">
      <label>{tr("Nome","Name")}<input name="name" maxLength={80} required defaultValue={value?.name ?? defaults.name} /></label>
      <label>{tr("Região do agente","Agent region")}<input name="region" readOnly={loading} value={region}
        onChange={e => {setRegion(e.target.value); setCatalog(undefined);}} placeholder={aws?.region ?? tr("Região padrão", "Default region")} /></label>
    </div>
    <label>{tr("Descrição", "Description")}<input name="description" required maxLength={512} defaultValue={value?.description ?? defaults.description} /></label>
    <div className="space-between">
      <h3>Amazon Bedrock</h3>
      <button type="button" className="secondary" disabled={!aws || loading} onClick={list}>
        {loading ? tr("Consultando…", "Loading…") : tr("Listar modelos", "List models")}</button>
    </div>
    {!aws && <p className="message">{tr("Salve a conexão AWS para consultar ou testar o catálogo.", "Save the AWS connection to list or test models.")}</p>}
    {catalog && <label>{catalog.models.length} {tr("modelos ativos","active models")} · {catalog.profiles.length} {tr("perfis","profiles")}
      <select value="" onChange={e => setModel(e.target.value)}>
        <option value="">{tr("Selecionar modelo ou perfil…","Select a model or profile…")}</option>
        <optgroup label={tr("Inferência direta","On demand")}>{direct?.map(m => <option key={m.id} value={m.id}>{m.name} · {m.id}</option>)}</optgroup>
        <optgroup label={tr("Perfis de inferência","Inference profiles")}>{catalog.profiles.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</optgroup>
        <optgroup label={tr("Exigem perfil ou provisionamento","Profile or provisioning required")}>
          {catalog.models.filter(m => !m.direct).map(m => <option key={m.id} disabled>{m.name} · {m.id}</option>)}
        </optgroup>
      </select>
    </label>}
    <label>{tr("ID do modelo ou ARN do perfil","Model ID or profile ARN")}<input name="model_id" required value={model}
      onChange={e => setModel(e.target.value)} placeholder={tr("Selecione ou digite manualmente", "Select or enter manually")} /></label>
    <div className="space-between probe">
      <small>{dirty || !row.version ? tr("Salve antes de testar.", "Save before testing.") :
        tr("Teste curto com o modelo salvo. Sujeito a cobrança.", "Short test of the saved model. Charges may apply.")}</small>
      <button type="button" className="secondary" disabled={!aws || dirty || !row.version || loading || probing} onClick={test}>
        {probing ? tr("Testando…","Testing…") : tr("Testar conexão","Test connection")}</button>
    </div>
    {!!error && <p className="message err" role="alert">{errorMessage(error, tr)}</p>}
    {probe && !dirty && <div role="status" className="message success">
      <strong>{probe.response}</strong> · {probe.latency_ms} ms · {probe.input_tokens ?? "—"} {tr("tokens de entrada","input tokens")} · {probe.output_tokens ?? "—"} {tr("de saída","output tokens")}
    </div>}
    <div className="space-between">
      <h3><label htmlFor="system_prompt">{tr("Prompt do sistema","System prompt")}</label></h3>
      <button className="linkbtn" type="button" onClick={() => {setPrompt(defaults.system_prompt); edit();}}>
        {tr("Restaurar padrão","Restore default")}</button>
    </div>
    <textarea id="system_prompt" name="system_prompt" rows={6} required maxLength={32000} value={prompt} onChange={e => setPrompt(e.target.value)} />
    <div className="pair">
      {(["temperature","top_p"] as const).map(k => <label key={k}>{k === "temperature" ? tr("Temperatura", "Temperature") : "Top P"}
        <input type="number" min="0" max="1" step="any" name={k} defaultValue={value?.[k] ?? ""} placeholder={tr("Padrão do modelo","Model default")} /></label>)}
    </div>
    <h3>{tr("Limites e ferramentas","Limits and tools")}</h3>
    <div className="triple">
      <label>{tr("Saída por chamada","Output per call")}<input name="max_tokens" required type="number" min="1" max="1000000" defaultValue={value?.max_tokens ?? 2048}/></label>
      <label>{tr("Tokens por execução","Tokens per run")}<input name="token_limit" required type="number" min="1" max="1000000000" defaultValue={value?.token_limit ?? 100000}/></label>
      <label>{tr("Custo por execução (R$)","Cost per run (BRL)")}<input name="cost_limit_brl" type="number" min="0.00000001" step="any" required defaultValue={value?.cost_limit_brl}/></label>
    </div>
    <div className="tool-list">{defaults.tools.map(tool => <label className="check" key={tool}>
      <input type="checkbox" name="tools" value={tool} defaultChecked={value?.tools.includes(tool) ?? true} />
      {tr(...labels[tool as keyof typeof labels])}</label>)}</div>
    <div className="triple">
      <label>Guardrail ID<input name="guardrail_id" defaultValue={value?.guardrail_id} /></label>
      <label>{tr("Versão do guardrail","Guardrail version")}<input name="guardrail_version" defaultValue={value?.guardrail_version} /></label>
      <label>Knowledge Base ID<input name="knowledge_base_id" defaultValue={value?.knowledge_base_id} /></label>
    </div>
  </>;
}
