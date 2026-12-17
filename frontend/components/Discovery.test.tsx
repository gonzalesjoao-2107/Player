// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PrefsProvider } from "./Prefs";
import { Discovery, parseConsumer } from "./Discovery";

const lead = { username: "ana", role: "tech_lead", backup_notice_pending: false, csrf_token: "csrf" };
const manager = { ...lead, username: "caio", role: "manager" };
const architect = { ...lead, username: "beto", role: "architect" };
const project = {
  id: 7, name: "Locadora", source_kind: "zip", repo_url: "", branch: "", has_token: false, status: "discovered",
  source_ready: true, correction_cycles: 0, created_by: "ana", consumers: [], evidence_period: "", evidence: null,
  discovery: { id: 1, round: 1, status: "discovered", comment: "", stop_reason: "", detail: null, rules_total: 3,
    rules_linked: 2, skipped_files: [], consumers_total: 2, consumers_in_map: 1, evidence_version: null, usage: { calls: 2, input_tokens: 2000, output_tokens: 1000, cost_brl: "105.0" } },
  artifacts: [{ name: "ARQUITETURA.md", version: 1, author: "agent:discovery" },
    { name: "HISTORIAS.md", version: 1, author: "agent:discovery" }],
  strategy: { offered: false, limit: 2, apps: 1, choice: null, reason: "", author: null, at: null, registry_version: null, confirmations: {} },
};
const offered = { ...project, strategy: { ...project.strategy, offered: true, apps: 3 } };
const chosen = { ...offered, strategy: { ...offered.strategy, choice: "keep", reason: "Menos risco", author: "beto", at: "2026-12-17T10:00:00",
  confirmations: { architect: { by: "beto", at: "2026-12-17T10:01:00" } } } };

function api(extra: (url: string, init?: RequestInit) => Response | undefined = () => undefined) {
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    const custom = extra(url, init);
    if (custom) return custom;
    if (url === "/api/projects") return Response.json([project]);
    if (url.endsWith("/versions")) return Response.json([{ version: 1, author: "agent:discovery" }]);
    if (url.includes("/artifacts/")) return Response.json({ name: "ARQUITETURA.md", version: 1, author: "x", content: "# Arquitetura" });
    return Response.json({}, { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

async function open(me = lead) {
  const user = userEvent.setup();
  render(<PrefsProvider><Discovery me={me} /></PrefsProvider>);
  await user.click(await screen.findByRole("button", { name: /Locadora/ }));
  return user;
}

beforeEach(() => {
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  localStorage.clear();
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("Discovery", () => {
  it("shows the metric, the cost and the document", async () => {
    api();
    await open();
    expect(await screen.findByText(/Regras com história: 2\/3/)).toBeTruthy();
    expect(screen.getByText(/R\$ 105.00/)).toBeTruthy();
    expect(await screen.findByDisplayValue("# Arquitetura")).toBeTruthy();
  });

  it("only the tech lead can create projects; the manager only reads", async () => {
    api();
    await open(manager);
    expect(screen.queryByRole("button", { name: "Novo projeto" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Rejeitar e rodar de novo" })).toBeNull();
    expect((await screen.findByLabelText("ARQUITETURA.md") as HTMLTextAreaElement).readOnly).toBe(true);
  });

  it("rejects only with a comment", async () => {
    const fetch = api((url, init) => url.endsWith("/reject") && init?.method === "POST"
      ? Response.json({ ...project, discovery: { ...project.discovery, round: 2 } }) : undefined);
    const user = await open(architect);
    const reject = screen.getByRole("button", { name: "Rejeitar e rodar de novo" }) as HTMLButtonElement;
    expect(reject.disabled).toBe(true);
    await user.type(screen.getByLabelText("Comentário para rejeitar a Descoberta"), "Faltou cobrança");
    await user.click(reject);
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/reject",
      expect.objectContaining({ body: JSON.stringify({ comment: "Faltou cobrança" }) })));
  });

  it("saves an edit against the version it loaded", async () => {
    const fetch = api((url, init) => init?.method === "PUT" ? Response.json({ version: 2 }) : undefined);
    const user = await open();
    const area = await screen.findByDisplayValue("# Arquitetura");
    await user.type(area, " editado");
    await user.click(screen.getByRole("button", { name: "Salvar nova versão" }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/artifacts/ARQUITETURA.md",
      expect.objectContaining({ method: "PUT", body: JSON.stringify({ content: "# Arquitetura editado", base_version: 1 }) })));
  });

  it("explains a stop by limit", async () => {
    api((url) => url === "/api/projects" ? Response.json([{ ...project, status: "stopped", artifacts: [],
      discovery: { ...project.discovery, status: "stopped", stop_reason: "limit_tokens", rules_total: null,
        detail: { consumed: { tokens: 1200, cost_brl: null }, limits: { tokens: 1000, cost_brl: "100" } } } }]) : undefined);
    await open();
    expect(await screen.findByText(/limite de tokens do agente foi atingido.*1200 \/ 1000/)).toBeTruthy();
  });

  it("shows the consumers measure and how many informed consumers reached the map", async () => {
    api();
    await open();
    expect(await screen.findByText(/Consumidores informados no mapa: 1\/2/)).toBeTruthy();
  });

  it("saves consumers and the period; the tech lead sends the CSV", async () => {
    const fetch = api((url, init) => url.endsWith("/inputs") || url.endsWith("/evidence") ? Response.json(project) : undefined);
    const user = await open();
    await user.type(screen.getByLabelText(/Consumidores que você conhece/), "Faturamento | fala com o time{enter}ERP Antigo");
    await user.type(screen.getByLabelText(/Período da captura/), "7 dias");
    await user.click(screen.getByRole("button", { name: "Salvar consumidores" }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/inputs", expect.objectContaining({
      method: "PUT", body: JSON.stringify({ consumers: [{ name: "Faturamento", note: "fala com o time" }, { name: "ERP Antigo", note: "" }], period: "7 dias" }) })));
    const send = screen.getByRole("button", { name: "Enviar CSV" }) as HTMLButtonElement;
    expect(send.disabled).toBe(true);
    await user.upload(screen.getByLabelText("CSV do SQL Profiler"), new File(["x"], "perfil.csv", { type: "text/csv" }));
    await user.click(send);
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/evidence", expect.objectContaining({ method: "POST" })));
    expect(screen.getByText(/Como capturar e exportar o SQL Profiler/)).toBeTruthy();
  });

  it("says why a CSV was refused", async () => {
    api((url) => url.endsWith("/evidence") ? Response.json({ detail: { code: "evidence_columns", field: "evidence", detail: "QtdExecucoes" } }, { status: 422 }) : undefined);
    const user = await open();
    await user.upload(screen.getByLabelText("CSV do SQL Profiler"), new File(["x"], "perfil.csv", { type: "text/csv" }));
    await user.click(screen.getByRole("button", { name: "Enviar CSV" }));
    expect(await screen.findByText(/não tem as colunas esperadas: QtdExecucoes/)).toBeTruthy();
  });

  it("lets the manager read the consumers but not change them", async () => {
    api((url) => url === "/api/projects" ? Response.json([{ ...project, consumers: [{ name: "ERP Antigo", note: "" }] }]) : undefined);
    await open(manager);
    expect((await screen.findByLabelText(/Consumidores que você conhece/) as HTMLTextAreaElement).readOnly).toBe(true);
    expect(screen.queryByRole("button", { name: "Enviar CSV" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Salvar consumidores" })).toBeNull();
  });

  it("reads the size from the consumer line and keeps old lines as notes", () => {
    expect(parseConsumer("Faturamento | grande | fala com o time")).toEqual({ name: "Faturamento", note: "fala com o time", size: "grande" });
    expect(parseConsumer("ERP | Médio")).toEqual({ name: "ERP", note: "", size: "medio" });
    expect(parseConsumer("ERP | grande demais | x")).toEqual({ name: "ERP", note: "grande demais | x" });
    expect(parseConsumer("Portal")).toEqual({ name: "Portal", note: "" });
    expect(parseConsumer(" | só nota")).toBeNull();
  });

  it("sends the size with the consumers", async () => {
    const fetch = api((url) => url.endsWith("/inputs") ? Response.json(project) : undefined);
    const user = await open();
    await user.type(screen.getByLabelText(/Consumidores que você conhece/), "Faturamento | grande | nota");
    await user.click(screen.getByRole("button", { name: "Salvar consumidores" }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/inputs", expect.objectContaining({
      body: JSON.stringify({ consumers: [{ name: "Faturamento", note: "nota", size: "grande" }], period: "" }) })));
  });

  it("does not show the database choice below the limit", async () => {
    api();
    await open();
    await screen.findByText(/Regras com história/);
    expect(screen.queryByText("Estratégia do banco")).toBeNull();
  });

  it("lets the architect record the choice with a reason", async () => {
    const fetch = api((url, init) => url === "/api/projects" ? Response.json([offered])
      : url.endsWith("/strategy") ? Response.json(chosen) : undefined);
    const user = await open(architect);
    expect(await screen.findByText(/3 aplicações usam o banco \(limite 2\)/)).toBeTruthy();
    const record = screen.getByRole("button", { name: "Registrar a escolha" }) as HTMLButtonElement;
    expect(record.disabled).toBe(true);
    await user.click(screen.getByLabelText("Migrar o banco"));
    await user.type(screen.getByLabelText("Justificativa"), "Menos risco");
    await user.click(record);
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/strategy", expect.objectContaining({
      method: "PUT", body: JSON.stringify({ choice: "migrate", reason: "Menos risco" }) })));
    expect(await screen.findByText(/Escolha registrada: manter o banco \(beto\)/)).toBeTruthy();
  });

  it("shows who confirmed and lets the other approver confirm", async () => {
    const fetch = api((url) => url === "/api/projects" ? Response.json([chosen])
      : url.endsWith("/strategy/confirm") ? Response.json(chosen) : undefined);
    const user = await open(lead);
    expect(await screen.findByText(/Arquiteto: confirmou \(beto\)/)).toBeTruthy();
    expect(screen.getByText(/Tech Lead: pendente/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Confirmar a escolha" }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/projects/7/strategy/confirm", expect.objectContaining({ method: "POST" })));
  });

  it("lets the manager read the choice but not change it, and offers the registry tab when keeping", async () => {
    api((url) => url === "/api/projects" ? Response.json([{ ...chosen, strategy: { ...chosen.strategy, registry_version: 1 } }]) : undefined);
    await open(manager);
    expect(await screen.findByText(/Tech Lead: pendente/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Registrar a escolha" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Confirmar a escolha" })).toBeNull();
    expect(screen.getByLabelText("Justificativa").matches(":disabled")).toBe(true);
    expect(screen.getByRole("button", { name: "BANCOS-MANTIDOS.md" })).toBeTruthy();
  });
});
