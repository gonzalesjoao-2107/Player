import { useState } from "react";
import { errorMessage, labels, settings, type Change, type Parameters, type Translate } from "@/lib/settings";

const measures = ["rules", "unit", "e2e"] as const;
const levels = ["minimum", "good", "excellent"] as const;
const scalar = ["shared_db_apps", "report_brl", "usd_brl"] as const;

export function parameterValues(form: FormData) {
  const prices = form.getAll("model_id").map((id, i) => ({
    model_id: id, input_usd: form.getAll("input_usd")[i], output_usd: form.getAll("output_usd")[i],
  }));
  const targets = measures.map(key => [key, Object.fromEntries(levels.map(level =>
    [level, form.get(key + "." + level)]))]);
  return {...Object.fromEntries(targets), prices, shared_db_apps: form.get("shared_db_apps"),
    report_brl: form.get("report_brl"), usd_brl: form.get("usd_brl") || null};
}

function diff(item: Change, tr: Translate) {
  const from = item.previous;
  const to = item.value;
  const changes: string[] = [];
  function compare(name: string, before: unknown, after: unknown) {
    if (before !== after) changes.push(name + " · " + (before ?? "—") + " → " + (after ?? "—"));
  }
  for (const m of measures) for (const k of levels) {
    compare(tr(...labels[m]) + " / " + tr(...labels[k]), from[m][k], to[m][k]);
  }
  for (const k of scalar) compare(tr(...labels[k]), from[k], to[k]);
  const price = (p: Parameters, id: string) => {
    const rate = p.prices.find(v => v.model_id === id);
    return rate && (rate.input_usd + " / " + rate.output_usd + " USD");
  };
  for (const id of new Set([...from.prices, ...to.prices].map(p => p.model_id))) {
    compare(id, price(from,id), price(to,id));
  }
  return changes;
}

function History({tr}: {tr: Translate}) {
  const [rows, setRows] = useState<Change[]>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  async function fetchHistory() {
    setBusy(true);
    setError(null);
    try {
      const page = await settings.history(rows?.at(-1)?.version);
      setRows([...(rows ?? []), ...page]);
    } catch (e) { setError(e); }
    finally { setBusy(false); }
  }
  return <div className="history">
    <div className="space-between">
      <h3>{tr("Histórico", "History")}</h3>
      {(!rows || (rows.at(-1)?.version ?? 0) > 1) && <button className="secondary" type="button" disabled={busy} onClick={fetchHistory}>
        {rows ? tr("Ver anteriores","View earlier") : tr("Consultar histórico","View history")}</button>}
    </div>
    {!!error && <p className="err" role="alert">{errorMessage(error,tr)}</p>}
    {rows?.length === 0 && <p>{tr("Nenhuma alteração registrada.", "No changes yet.")}</p>}
    {rows?.map(item => <div key={item.version} className="message">
      <b>v{item.version} · {item.author}</b> · {new Date(item.created_at!).toLocaleString(tr("pt-BR","en-US"))}
      {diff(item,tr).map(change => <div key={change}>{change}</div>)}
    </div>)}
  </div>;
}

export function ParametersForm({value, tr, edit}: {value: Parameters; tr: Translate; edit: () => void}) {
  const [prices, setPrices] = useState(() => value.prices.map((p,i) => ({...p, id: i})));
  return <>
    <p className="hint">{tr("As mudanças ficam no histórico e valem para as próximas execuções.",
      "Changes are recorded and apply to future runs.")}</p>
    <h3>{tr("Coberturas (%)","Coverage (%)")}</h3>
    <small>{tr("A cobertura deve superar o piso. Use faixas crescentes até 100%.",
      "Coverage must exceed the floor. Set increasing thresholds up to 100%.")}</small>
    {measures.map(key => <div key={key} className="targets">
      <b>{tr(...labels[key])}</b>
      {levels.map(level => <label key={level}>{tr(...labels[level])}
        <input name={key + "." + level} type="number" step="any" min="0" max="100" required defaultValue={value[key][level]} />
      </label>)}
    </div>)}
    <h3>{tr("Dados e orçamento", "Data and budget")}</h3>
    <div className="triple">
      {scalar.map(key => <label key={key}>{tr(...labels[key])}
        <input name={key} type="number" min={key === "shared_db_apps" ? 2 : 0.00000001}
          step={key === "shared_db_apps" ? 1 : "any"} required={key !== "usd_brl" || prices.length > 0}
          defaultValue={value[key] ?? ""} />
      </label>)}
    </div>
    <small>{tr("O valor do relatório sinaliza quando anexar a estimativa à aprovação. O limite de gasto é configurado por agente.",
      "The report threshold triggers a cost estimate for approval. Spending limits are configured per agent.")}</small>
    <div className="space-between">
      <h3>{tr("Preços em USD por mil tokens", "USD prices per thousand tokens")}</h3>
      <button type="button" className="secondary" onClick={() => {
        setPrices([...prices, {id: (prices.at(-1)?.id ?? -1)+1, model_id:"", input_usd:"", output_usd:""}]);
        edit();
      }}>{tr("Adicionar modelo", "Add model")}</button>
    </div>
    {!prices.length && <p className="hint">{tr("Sem preços definidos. Informe o câmbio e os valores do modelo para calcular custos.",
      "No prices yet. Enter the exchange rate and model prices for cost estimates.")}</p>}
    {prices.map(row => <div className="price" key={row.id}>
      <label>{tr("Modelo ou perfil", "Model or profile")}<input required name="model_id" defaultValue={row.model_id}/></label>
      {(["input_usd","output_usd"] as const).map(field => <label key={field}>
        {field === "input_usd" ? tr("Entrada", "Input") : tr("Saída", "Output")}
        <input name={field} type="number" min="0.00000001" step="any" required defaultValue={row[field]} />
      </label>)}
      <button type="button" className="linkbtn" onClick={() => {
        setPrices(prices.filter(p => p.id !== row.id)); edit();
      }}>{tr("Remover","Remove")}</button>
    </div>)}
    <History tr={tr} />
  </>;
}
