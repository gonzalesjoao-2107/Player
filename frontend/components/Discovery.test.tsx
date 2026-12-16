// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PrefsProvider } from "./Prefs";
import { Discovery } from "./Discovery";

const lead = { username: "ana", role: "tech_lead", backup_notice_pending: false, csrf_token: "csrf" };
const manager = { ...lead, username: "caio", role: "manager" };
const architect = { ...lead, username: "beto", role: "architect" };
const project = {
  id: 7, name: "Locadora", source_kind: "zip", repo_url: "", branch: "", has_token: false, status: "discovered",
  source_ready: true, correction_cycles: 0, created_by: "ana",
  discovery: { id: 1, round: 1, status: "discovered", comment: "", stop_reason: "", detail: null, rules_total: 3,
    rules_linked: 2, skipped_files: [], usage: { calls: 2, input_tokens: 2000, output_tokens: 1000, cost_brl: "105.0" } },
  artifacts: [{ name: "ARQUITETURA.md", version: 1, author: "agent:discovery" },
    { name: "HISTORIAS.md", version: 1, author: "agent:discovery" }],
};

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
});
