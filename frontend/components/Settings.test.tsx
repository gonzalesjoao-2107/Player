// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PrefsProvider } from "./Prefs";
import { Settings } from "./Settings";

const me = { username: "ana", role: "tech_lead", backup_notice_pending: false, csrf_token: "csrf" };
const defaults = { name: "Testes", description: "Verifica contratos.", system_prompt: "Prompt padrão do servidor",
  tools: ["read_source", "run_tests"] };
const target = { minimum: 95, good: 98, excellent: 100 };
const configuration = {
  parameters: { version: 0, value: { rules: target, unit: target, e2e: target, shared_db_apps: 2,
    report_brl: "200", usd_brl: null, prices: [] } },
  aws: { version: 1, value: { profile: "", role_arn: "", region: "us-east-2", account_id: "123456789012",
    max_cycles: 3, human_approvals: true } },
  agents: Object.fromEntries(["discovery", "coding", "testing", "infra"].map(key =>
    [key, { version: 0, value: null, defaults }])),
};

function route(extra: Record<string, () => Response> = {}) {
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    const key = Object.keys(extra).find(k => url.startsWith(k));
    if (key) return extra[key]();
    if (url === "/api/settings") return Response.json(configuration);
    if (init?.method === "PUT") return Response.json({ version: 1, value: JSON.parse(String(init.body)) });
    return Response.json({}, { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

async function openAgent() {
  const user = userEvent.setup();
  render(<PrefsProvider><Settings me={me} /></PrefsProvider>);
  await user.click(await screen.findByRole("button", { name: /^Testes/ }));
  await screen.findByLabelText("Prompt do sistema");
  return user;
}

beforeEach(() => {
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  localStorage.clear();
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("Settings de agente", () => {
  it("restaura o prompt padrão do servidor", async () => {
    route();
    const user = await openAgent();
    const prompt = screen.getByLabelText("Prompt do sistema") as HTMLTextAreaElement;
    expect(prompt.value).toBe(defaults.system_prompt);
    await user.clear(prompt);
    await user.type(prompt, "edição local");
    expect(prompt.value).toBe("edição local");
    await user.click(screen.getByRole("button", { name: "Restaurar padrão" }));
    expect(prompt.value).toBe(defaults.system_prompt);
    expect(screen.getByText("Não salvo")).toBeTruthy();
  });

  it("escolhe o modelo do catálogo e aceita digitação manual", async () => {
    route({ "/api/settings/models": () => Response.json({
      models: [{ id: "amazon.nova-lite", name: "Nova Lite", direct: true },
               { id: "provisioned.only", name: "Só provisionado", direct: false }],
      profiles: [{ id: "arn:aws:bedrock:us-east-2:123456789012:inference-profile/us.nova", name: "Nova perfil" }] }) });
    const user = await openAgent();
    await user.click(screen.getByRole("button", { name: "Listar modelos" }));
    const picker = await screen.findByRole("combobox");
    const field = screen.getByLabelText("ID do modelo ou ARN do perfil") as HTMLInputElement;
    await user.selectOptions(picker, "amazon.nova-lite");
    expect(field.value).toBe("amazon.nova-lite");
    // Modelo que exige perfil ou provisionamento não pode ser escolhido.
    expect((screen.getByRole("option", { name: /Só provisionado/ }) as HTMLOptionElement).disabled).toBe(true);
    await user.clear(field);
    await user.type(field, "meu.modelo:1");
    expect(field.value).toBe("meu.modelo:1");
  });

  it("envia região em branco como nula, sem erro de validação", async () => {
    const fetch = route();
    const user = await openAgent();
    await user.type(screen.getByLabelText("Região do agente"), "   ");
    await user.type(screen.getByLabelText("ID do modelo ou ARN do perfil"), "amazon.nova-lite");
    await user.type(screen.getByLabelText(/Custo por execução/), "10");
    await user.click(screen.getByRole("button", { name: "Salvar alterações" }));
    await waitFor(() => expect(screen.getByText("Alterações salvas")).toBeTruthy());
    const put = fetch.mock.calls.find(([, init]) => init?.method === "PUT")!;
    expect(put[0]).toBe("/api/settings/agents/testing?version=0");
    expect(JSON.parse(String(put[1]!.body)).region).toBeNull();
  });

  it("diz em texto se o agente está configurado ou pendente", async () => {
    route();
    render(<PrefsProvider><Settings me={me} /></PrefsProvider>);
    expect(await screen.findByRole("button", { name: /Conexão AWS\s*Configurado/ })).toBeTruthy();
    expect(screen.getByRole("button", { name: /^Testes\s*Pendente/ })).toBeTruthy();
  });

  it("mostra o motivo da recusa do servidor", async () => {
    route({ "/api/settings/agents": () => Response.json(
      { detail: { code: "guardrail_pair", field: "" } }, { status: 422 }) });
    const user = await openAgent();
    await user.type(screen.getByLabelText("ID do modelo ou ARN do perfil"), "amazon.nova-lite");
    await user.type(screen.getByLabelText(/Custo por execução/), "10");
    await user.click(screen.getByRole("button", { name: "Salvar alterações" }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/guardrail/i);
  });
});
