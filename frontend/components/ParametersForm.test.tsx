// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PrefsProvider } from "./Prefs";
import { Settings } from "./Settings";

const manager = { username: "caio", role: "manager", backup_notice_pending: false, csrf_token: "csrf" };
const target = (minimum: number, good: number, excellent: number) => ({ minimum, good, excellent });
const initial = { rules: target(95, 98, 100), unit: target(90, 93, 95), e2e: target(90, 95, 100),
  shared_db_apps: 2, report_brl: "200", usd_brl: null, prices: [] };
const changed = { ...initial, rules: target(96, 98, 100) };

function serve(extra: Record<string, () => Response> = {}) {
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    const key = Object.keys(extra).find(k => url.startsWith(k));
    if (key) return extra[key]();
    if (url === "/api/settings") return Response.json({ parameters: { version: 1, value: initial, author: "ana" } });
    if (init?.method === "PUT") return Response.json({ version: 2, value: JSON.parse(String(init.body)), author: "caio" });
    return Response.json({}, { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

beforeEach(() => {
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  localStorage.clear();
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("Metas e limites", () => {
  it("envia o novo mínimo e mostra a versão salva", async () => {
    const fetch = serve();
    const user = userEvent.setup();
    render(<PrefsProvider><Settings me={manager} /></PrefsProvider>);
    const rules = (await screen.findByText("Regras de negócio")).parentElement!;
    const minimum = within(rules).getByLabelText("Piso") as HTMLInputElement;
    expect(minimum.value).toBe("95");
    await user.clear(minimum);
    await user.type(minimum, "96");
    await user.click(screen.getByRole("button", { name: "Salvar alterações" }));
    await waitFor(() => expect(screen.getByText("Alterações salvas")).toBeTruthy());
    const put = fetch.mock.calls.find(([, init]) => init?.method === "PUT")!;
    expect(put[0]).toBe("/api/settings/parameters?version=1");
    expect(JSON.parse(String(put[1]!.body)).rules).toEqual({ minimum: "96", good: "98", excellent: "100" }); // o servidor converte o texto em número
  });

  it("mostra autor, data, valor anterior e novo no histórico", async () => {
    serve({ "/api/settings/parameters/history": () => Response.json([
      { version: 1, author: "caio", created_at: "2026-12-15T12:00:00Z", value: changed, previous: initial }]) });
    const user = userEvent.setup();
    render(<PrefsProvider><Settings me={manager} /></PrefsProvider>);
    await user.click(await screen.findByRole("button", { name: "Consultar histórico" }));
    expect(await screen.findByText(/v1 · caio/)).toBeTruthy();
    expect(screen.getByText("Regras de negócio / Piso · 95 → 96")).toBeTruthy();
    expect(screen.getByText(/2026/)).toBeTruthy();
  });

  it("mostra o motivo quando o servidor recusa as faixas", async () => {
    serve({ "/api/settings/parameters": () => Response.json(
      { detail: { code: "threshold_order", field: "" } }, { status: 422 }) });
    const user = userEvent.setup();
    render(<PrefsProvider><Settings me={manager} /></PrefsProvider>);
    const rules = (await screen.findByText("Regras de negócio")).parentElement!;
    const minimum = within(rules).getByLabelText("Piso");
    await user.clear(minimum);
    await user.type(minimum, "99");
    await user.click(screen.getByRole("button", { name: "Salvar alterações" }));
    expect((await screen.findByRole("alert")).textContent).toMatch(/níveis precisam crescer/);
  });

  it("não oferece a configuração de AWS e agentes ao Gestor", async () => {
    serve();
    render(<PrefsProvider><Settings me={manager} /></PrefsProvider>);
    await screen.findByText("Regras de negócio");
    expect(screen.queryByRole("button", { name: /Conexão AWS/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /^Testes/ })).toBeNull();
  });
});
