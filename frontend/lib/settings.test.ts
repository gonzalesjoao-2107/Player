import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./api";
import { errorMessage, settings, translate } from "./settings";

afterEach(() => vi.unstubAllGlobals());

describe("Configurações", () => {
  it("consulta o catálogo por região e revisão, sem inferência", async () => {
    const fetch = vi.fn().mockResolvedValue(Response.json({models: [], profiles: []}));
    vi.stubGlobal("fetch", fetch);
    await settings.models(2, "us-east-2");
    expect(fetch).toHaveBeenCalledWith("/api/settings/models?aws_version=2&region=us-east-2",
      expect.objectContaining({credentials: "same-origin"}));
  });

  it("envia somente versões e CSRF ao testar o agente salvo", async () => {
    const fetch = vi.fn().mockResolvedValue(Response.json({response:"OK"}));
    vi.stubGlobal("fetch", fetch);
    await settings.probe("discovery", 3, 2, "test");
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe("/api/settings/agents/discovery/test?version=3&aws_version=2");
    expect(init.method).toBe("POST");
    expect(init.headers["X-CSRF-Token"]).toBe("test");
    expect(init.body).toBeUndefined();
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("explica falhas em português e inglês", async () => {
    const fetch = vi.fn().mockResolvedValue(Response.json({detail:"region"}, {status:502}));
    vi.stubGlobal("fetch", fetch);
    await expect(settings.models(1, "")).rejects.toMatchObject({code:"region"});
    const failure = new ApiError(502, "model_access");
    expect(errorMessage(failure, translate("pt"))).toMatch(/Acesso negado/);
    expect(errorMessage(failure, translate("en"))).toMatch(/access denied/);
  });

  it("nomeia a ferramenta recusada pelo servidor", () => {
    const failure = new ApiError(422, "tools");
    expect(errorMessage(failure, translate("pt"))).toMatch(/Ferramenta não permitida/);
    expect(errorMessage(failure, translate("en"))).toMatch(/Tool not allowed/);
  });
});
