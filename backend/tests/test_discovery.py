import io
import subprocess
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.configuration.bedrock import ProviderError
from app.db import SessionLocal
from app.discovery import ingest, runner
from app.discovery import models as m

SAMPLE = Path(__file__).parent / "fixtures" / "legacy-sample"
AGENT = {"name": "Descoberta", "description": "Mapeia o legado", "model_id": "sample.model",
         "system_prompt": "Você é o Agente de Descoberta.", "cost_limit_brl": "100", "tools": ["read_source"],
         "max_tokens": 100, "token_limit": 100000}
ARCH = "## Stack atual\n.NET Framework 4.7.2 + MySQL\n## Regras de negócio\n- RN-001 filme alugado não é excluído\n- RN-002 título obrigatório\n- RN-003 cópias não negativas\n"
STORIES_ALL = "### História 1 — Excluir filme\nRegras: RN-001, RN-002, RN-003\n"
STORIES_PARTIAL = "### História 1 — Excluir filme\nRegras: RN-001\n"


class FakeProvider:
    def __init__(self, stories=STORIES_ALL, arch=ARCH, tokens=(1000, 500), stop="end_turn", fail=None):
        self.calls, self.stories, self.arch, self.tokens, self.stop, self.fail = [], stories, arch, tokens, stop, fail

    def converse(self, agent, system, user):
        self.calls.append({"system": system, "user": user})
        if self.fail:
            raise ProviderError(self.fail)
        text = self.stories if "produza HISTORIAS.md" in user else self.arch
        return {"text": text, "input_tokens": self.tokens[0], "output_tokens": self.tokens[1], "stop_reason": self.stop}


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("MODERNIZA_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("MODERNIZA_DISCOVERY_INLINE", "true")
    monkeypatch.setenv("MODERNIZA_SECRET_KEY", Fernet.generate_key().decode())


@pytest.fixture()
def provider(monkeypatch):
    fake = FakeProvider()
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fake)
    return fake


def login(client, user="ana", password="s1"):
    r = client.post("/api/auth/login", json={"username": user, "password": password})
    client.headers["x-csrf-token"] = r.json()["csrf_token"]


def configure(client, agent=None, params=None):
    login(client)
    assert client.put("/api/settings/agents/discovery?version=0", json={**AGENT, **(agent or {})}).status_code == 200
    if params:
        assert client.put("/api/settings/parameters?version=0", json=params).status_code == 200


PRICES = {"prices": [{"model_id": "sample.model", "input_usd": "3", "output_usd": "15"}], "usd_brl": "5"}


def sample_zip(extra=None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for path in SAMPLE.rglob("*"):
            if path.is_file():
                z.write(path, path.relative_to(SAMPLE).as_posix())
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buf.getvalue()


def zip_project(client, **body):
    r = client.post("/api/projects", json={"name": "Locadora", "source_kind": "zip", **body})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    r = client.post(f"/api/projects/{pid}/source", content=sample_zip())
    assert r.status_code == 200, r.text
    return pid


def test_zip_to_documents_with_metric_and_dotnet_target(client, provider):
    configure(client, params=PRICES)
    pid = zip_project(client)
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "discovered" and body["discovery"]["round"] == 1
    assert (body["discovery"]["rules_total"], body["discovery"]["rules_linked"]) == (3, 3)
    arch = client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()
    assert arch["version"] == 1 and ".NET 10" in arch["content"] and len(arch["sha256"]) == 64
    assert client.get(f"/api/projects/{pid}/artifacts/HISTORIAS.md").json()["version"] == 1
    # o binário e a pasta bin nunca vão ao modelo
    sent = provider.calls[0]["user"]
    assert "FilmeDAO.cs" in sent and "Locadora.exe" not in sent and "MZ" not in sent


def test_metric_counts_unlinked_rules(client, monkeypatch):
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(stories=STORIES_PARTIAL))
    configure(client)
    pid = zip_project(client)
    d = client.post(f"/api/projects/{pid}/discover").json()["discovery"]
    assert (d["rules_total"], d["rules_linked"]) == (3, 1)


def test_database_target_and_volumetry_in_prompt(client, provider):
    configure(client)
    pid = zip_project(client, volumetry={"transactions_per_second": 50, "records": "filmes: 2M"})
    client.post(f"/api/projects/{pid}/discover")
    assert "50" in provider.calls[0]["user"] and "filmes: 2M" in provider.calls[0]["user"]
    assert "Banco alvo" in provider.calls[0]["user"] and "De -> Para" in provider.calls[0]["user"]


def test_missing_volumetry_asks_for_a_marked_estimate(client, provider):
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    assert "não informou a volumetria" in provider.calls[0]["user"] and "suposição" in provider.calls[0]["user"]


def test_ingestion_failures_keep_project_created(client):
    configure(client)
    pid = client.post("/api/projects", json={"name": "x", "source_kind": "zip"}).json()["id"]
    r = client.post(f"/api/projects/{pid}/source", content=b"not a zip")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "zip_corrupt"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("../evil.txt", "x")
    r = client.post(f"/api/projects/{pid}/source", content=buf.getvalue())
    assert r.status_code == 422 and r.json()["detail"]["code"] == "zip_unsafe"
    project = client.get(f"/api/projects/{pid}").json()
    assert project["status"] == "created" and project["source_ready"] is False
    assert client.post(f"/api/projects/{pid}/discover").status_code == 409


def test_git_clone_is_read_only_and_token_stays_out_of_the_command(client, monkeypatch):
    configure(client)
    seen = {}

    def fake_run(command, env, **kwargs):
        seen["command"], seen["env"] = command, env
        dest = Path(command[-1])
        (dest / ".git").mkdir(parents=True)
        (dest / ".git" / "pack").write_text("x")
        (dest / ".git" / "pack").chmod(0o444)
        (dest / "A.cs").write_text("class A {}")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(ingest.subprocess, "run", fake_run)
    r = client.post("/api/projects", json={"name": "g", "source_kind": "git", "branch": "main", "token": "ghp_secret",
                                           "repo_url": "https://github.com/acme/legacy"})
    assert r.status_code == 201 and "ghp_secret" not in r.text and r.json()["has_token"] is True
    pid = r.json()["id"]
    assert client.post(f"/api/projects/{pid}/source").json()["source_ready"] is True
    assert "ghp_secret" not in " ".join(seen["command"]) and "--depth" in seen["command"]
    assert "Authorization" in seen["env"]["GIT_CONFIG_VALUE_0"]
    assert not (Path(ingest.__file__).parent / ".git").exists() and not any(Path(seen["command"][-1]).glob(".git"))


def test_git_invalid_credential_reports_cause(client, monkeypatch):
    configure(client)
    monkeypatch.setattr(ingest.subprocess, "run", lambda c, **k: subprocess.CompletedProcess(
        c, 128, "", "fatal: Authentication failed for 'https://github.com/acme/legacy'"))
    pid = client.post("/api/projects", json={"name": "g", "source_kind": "git", "token": "ghp_x",
                                             "repo_url": "https://github.com/acme/legacy"}).json()["id"]
    r = client.post(f"/api/projects/{pid}/source")
    assert r.status_code == 422 and r.json()["detail"]["code"] == "git_auth" and "ghp_x" not in r.text
    assert client.get(f"/api/projects/{pid}").json()["status"] == "created"
    assert client.post("/api/projects", json={"name": "g", "source_kind": "git",
                                              "repo_url": "http://insecure/x"}).status_code == 422


def test_token_is_encrypted_and_never_returned(client, monkeypatch):
    configure(client)
    pid = client.post("/api/projects", json={"name": "g", "source_kind": "git", "token": "ghp_secret",
                                             "repo_url": "https://github.com/acme/legacy"}).json()["id"]
    for path in ("", f"/{pid}"):
        assert "ghp_secret" not in client.get("/api/projects" + path).text
    with SessionLocal() as db:
        stored = db.get(m.Project, pid).token_enc
    assert stored and "ghp_secret" not in stored
    monkeypatch.setenv("MODERNIZA_SECRET_KEY", "")
    r = client.post("/api/projects", json={"name": "h", "source_kind": "git", "token": "ghp_secret",
                                           "repo_url": "https://github.com/acme/legacy"})
    assert r.status_code == 503 and "ghp_secret" not in r.text
    bad = client.post("/api/projects", json={"name": "h", "source_kind": "git", "token": "ghp_secret",
                                             "repo_url": "https://github.com/acme/legacy", "extra": 1})
    assert bad.status_code == 422 and "ghp_secret" not in bad.text


def test_edit_keeps_previous_version_and_roles(client, provider):
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    path = f"/api/projects/{pid}/artifacts/ARQUITETURA.md"
    login(client, "beto", "s2")
    r = client.put(path, json={"content": "# editado", "base_version": 1})
    assert r.status_code == 200 and r.json()["version"] == 2 and r.json()["author"] == "beto"
    assert client.put(path, json={"content": "# de novo", "base_version": 1}).status_code == 409
    assert [v["version"] for v in client.get(path + "/versions").json()] == [2, 1]
    assert ".NET" in client.get(path + "?version=1").json()["content"]
    login(client, "caio", "s3")
    assert client.get(path).status_code == 200
    assert client.put(path, json={"content": "x", "base_version": 2}).status_code == 403
    assert client.post(f"/api/projects/{pid}/reject", json={"comment": "x"}).status_code == 403
    assert client.post("/api/projects", json={"name": "z", "source_kind": "zip"}).status_code == 403
    client.cookies.clear()
    assert client.get("/api/projects").status_code == 401


def test_rejection_runs_again_with_comment_and_history_without_correction_cycle(client, provider):
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    assert client.post(f"/api/projects/{pid}/reject", json={"comment": ""}).status_code == 422
    login(client, "beto", "s2")
    body = client.post(f"/api/projects/{pid}/reject", json={"comment": "Faltou o módulo de cobrança"}).json()
    assert body["discovery"]["round"] == 2 and body["status"] == "discovered" and body["correction_cycles"] == 0
    second = provider.calls[2]["user"]
    assert "Faltou o módulo de cobrança" in second and "Versão anterior de ARQUITETURA.md" in second
    assert client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()["version"] == 2
    assert client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md?version=1").status_code == 200


def test_free_text_reaches_the_prompt_masked(client, provider):
    configure(client)
    pid = zip_project(client, volumetry={"records": "contato ana@x.com, CPF 123.456.789-09"})
    client.post(f"/api/projects/{pid}/discover")
    assert "ana@x.com" not in provider.calls[0]["user"] and "[EMAIL]" in provider.calls[0]["user"]
    login(client, "beto", "s2")
    client.post(f"/api/projects/{pid}/reject", json={"comment": "Falar com bia@y.com ou 987.654.321-00"})
    second = provider.calls[2]["user"]
    assert "bia@y.com" not in second and "987.654.321-00" not in second and "[EMAIL]" in second and "[CPF]" in second


def test_usage_per_call_with_price_and_without(client, provider):
    configure(client, params=PRICES)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    rows = client.get(f"/api/projects/{pid}/usage").json()
    assert len(rows) == 2 and rows[0]["input_tokens"] == 1000 and rows[0]["output_tokens"] == 500
    # (1000/1000*3 + 500/1000*15) * 5 = 52,5
    assert Decimal(rows[0]["cost_brl"]) == Decimal("52.5") and Decimal(rows[0]["usd_brl"]) == 5
    usage = client.get(f"/api/projects/{pid}").json()["discovery"]["usage"]
    assert usage["calls"] == 2 and Decimal(usage["cost_brl"]) == Decimal("105")


def test_usage_without_price_records_tokens_only(client, provider):
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    rows = client.get(f"/api/projects/{pid}/usage").json()
    assert rows[0]["cost_brl"] is None and rows[0]["input_tokens"] == 1000


def test_token_limit_interrupts_and_discards_partial_documents(client, monkeypatch):
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(tokens=(600, 600)))
    configure(client, agent={"token_limit": 1000})
    pid = zip_project(client)
    body = client.post(f"/api/projects/{pid}/discover").json()
    d = body["discovery"]
    assert body["status"] == "stopped" and d["stop_reason"] == "limit_tokens"
    assert d["detail"]["consumed"]["tokens"] == 1200 and d["detail"]["limits"]["tokens"] == 1000
    assert body["artifacts"] == [] and d["usage"]["calls"] == 1


def test_cost_limit_interrupts(client, monkeypatch):
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider())
    configure(client, agent={"cost_limit_brl": "50"}, params=PRICES)
    pid = zip_project(client)
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "stopped" and body["discovery"]["stop_reason"] == "limit_cost"
    assert body["discovery"]["detail"]["limits"]["cost_brl"] == "50.00000000" or \
        Decimal(body["discovery"]["detail"]["limits"]["cost_brl"]) == 50


def test_cost_limit_ignored_without_price(client, provider):
    configure(client, agent={"cost_limit_brl": "0.01"})
    pid = zip_project(client)
    assert client.post(f"/api/projects/{pid}/discover").json()["status"] == "discovered"


def test_provider_failure_and_truncated_output(client, monkeypatch):
    configure(client)
    pid = zip_project(client)
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(fail="quota"))
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "failed" and body["discovery"]["stop_reason"] == "quota"
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(stop="max_tokens"))
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "failed" and body["discovery"]["stop_reason"] == "output_truncated"
    assert body["discovery"]["round"] == 2 and body["artifacts"] == []


def test_requires_agent_and_source(client, provider):
    login(client)
    pid = zip_project(client)
    assert client.post(f"/api/projects/{pid}/discover").json()["detail"] == "configure_agent"
    other = client.post("/api/projects", json={"name": "o", "source_kind": "zip"}).json()["id"]
    assert client.post(f"/api/projects/{other}/discover").status_code == 409


def test_runs_pin_agent_and_parameter_versions(client, provider):
    configure(client)
    pid = zip_project(client)
    d = client.post(f"/api/projects/{pid}/discover").json()["discovery"]
    assert d["agent_version"] == 1 and d["parameters_version"] == 0


def test_select_files_skips_build_output_binaries_and_oversize(tmp_path):
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "x.cs").write_text("class X {}")
    (tmp_path / "packages").mkdir()
    (tmp_path / "packages" / "y.cs").write_text("class Y {}")
    (tmp_path / "Real.cs").write_text("class R {}")
    (tmp_path / "App.csproj").write_text("<TargetFrameworkVersion>v4.6.1</TargetFrameworkVersion>")
    (tmp_path / "bad.cs").write_bytes(b"\0\0binary")
    (tmp_path / "huge.sql").write_text("a" * (ingest.MAX_FILE_BYTES + 1))
    (tmp_path / "logo.png").write_bytes(b"png")
    sel = ingest.select_files(tmp_path)
    assert {p for p, _ in sel.files} == {"Real.cs", "App.csproj"} and sel.dotnet_framework is True
    reasons = " ".join(sel.skipped)
    assert "bad.cs (binário)" in reasons and "huge.sql (grande demais)" in reasons and "logo.png" in reasons
    assert "bin/x.cs" not in reasons  # pastas ignoradas nem entram na lista


def test_select_files_respects_budget_and_file_count(tmp_path):
    for i in range(310):
        (tmp_path / f"f{i:03}.cs").write_text("x" * 10)
    sel = ingest.select_files(tmp_path)
    assert len(sel.files) == ingest.MAX_SELECTED_FILES and sel.skipped
    small = ingest.select_files(tmp_path, budget_bytes=35)
    assert len(small.files) == 3 and "limite de contexto" in small.skipped[-1]


def test_skipped_files_are_recorded_on_the_round(client, provider):
    configure(client)
    pid = zip_project(client)
    d = client.post(f"/api/projects/{pid}/discover").json()["discovery"]
    assert d["skipped_files"] == []  # o legado de exemplo cabe inteiro no contexto


def test_documents_lose_the_code_fence_models_add(client, monkeypatch):
    fenced = FakeProvider(arch="```markdown\n" + ARCH + "```", stories="```\n" + STORIES_ALL + "```")
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fenced)
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    for name in ("ARQUITETURA.md", "HISTORIAS.md"):
        assert "```" not in client.get(f"/api/projects/{pid}/artifacts/{name}").json()["content"]


def test_no_text_inside_the_context_fails_instead_of_guessing(client, provider):
    configure(client, agent={"max_tokens": 600, "token_limit": 1000})
    pid = zip_project(client)
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "failed" and body["discovery"]["stop_reason"] == "no_source_files"
    assert provider.calls == [] and body["artifacts"] == []


def test_finishing_past_the_limit_is_flagged(client, monkeypatch):
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(tokens=(300, 100)))
    configure(client, agent={"token_limit": 700})
    pid = zip_project(client)
    d = client.post(f"/api/projects/{pid}/discover").json()["discovery"]
    assert d["status"] == "discovered" and d["detail"]["over_limit"] is True


def test_converse_sends_the_agent_settings_and_returns_usage():
    from unittest.mock import MagicMock
    from app.configuration.bedrock import BedrockProvider
    from app.configuration.schemas import AgentConfig

    provider = BedrockProvider.__new__(BedrockProvider)
    provider.session = MagicMock()
    runtime = provider.session.client.return_value
    runtime.converse.return_value = {"output": {"message": {"content": [{"text": "doc"}]}},
                                     "usage": {"inputTokens": 7, "outputTokens": 3}, "stopReason": "end_turn"}
    agent = AgentConfig.model_validate({**AGENT, "temperature": 0.2, "guardrail_id": "abc", "guardrail_version": "1"})
    result = provider.converse(agent, "sistema", "usuário")
    assert result == {"text": "doc", "input_tokens": 7, "output_tokens": 3, "stop_reason": "end_turn"}
    request = runtime.converse.call_args.kwargs
    assert request["system"] == [{"text": "sistema"}] and request["inferenceConfig"]["maxTokens"] == 100
    assert request["inferenceConfig"]["temperature"] == 0.2 and request["guardrailConfig"]["guardrailVersion"] == "1"


def test_converse_counts_cached_prompt_tokens_as_input():
    from unittest.mock import MagicMock
    from app.configuration.bedrock import BedrockProvider
    from app.configuration.schemas import AgentConfig

    provider = BedrockProvider.__new__(BedrockProvider)
    provider.session = MagicMock()
    provider.session.client.return_value.converse.return_value = {
        "output": {"message": {"content": [{"reasoningContent": {"redactedContent": b"x"}}, {"text": "doc"}]}},
        "usage": {"inputTokens": 4, "outputTokens": 168, "cacheReadInputTokens": 10, "cacheWriteInputTokens": 5666},
        "stopReason": "end_turn"}
    result = provider.converse(AgentConfig.model_validate(AGENT), "s", "u")
    assert result["text"] == "doc" and result["input_tokens"] == 4 + 10 + 5666


def test_zip_with_absolute_or_failed_reingest_keeps_the_previous_source(client, provider):
    configure(client)
    pid = zip_project(client)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("C:/Windows/evil.txt", "x")
        z.writestr("/etc/evil.txt", "x")
    r = client.post(f"/api/projects/{pid}/source", content=buf.getvalue())
    assert r.status_code == 422 and r.json()["detail"]["code"] == "zip_unsafe"
    # a fonte anterior continua utilizável
    assert client.post(f"/api/projects/{pid}/discover").json()["status"] == "discovered"


def test_rerun_budget_discounts_the_previous_documents(client, monkeypatch):
    seen = {}

    class Spy(FakeProvider):
        def converse(self, agent, system, user):
            seen.setdefault("sizes", []).append(len(user))
            return super().converse(agent, system, user)

    monkeypatch.setattr(runner, "build_provider", lambda db, agent: Spy(arch=ARCH + "x" * 3000))
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    client.post(f"/api/projects/{pid}/reject", json={"comment": "mais detalhe"})
    assert seen["sizes"][2] > seen["sizes"][0]  # a segunda rodada leva os documentos anteriores


def test_cuts_are_written_into_the_document_and_the_prompt(client, provider, monkeypatch):
    from app.discovery import ingest as ing
    monkeypatch.setattr(ing, "MAX_SELECTED_FILES", 1)
    configure(client)
    pid = zip_project(client)
    client.post(f"/api/projects/{pid}/discover")
    doc = client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()["content"]
    assert "## Arquivos fora do contexto" in doc and "limite de contexto" in doc
    assert "ficaram de fora do contexto" in provider.calls[0]["user"]


def test_empty_model_output_fails_the_round(client, monkeypatch):
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: FakeProvider(arch="   "))
    configure(client)
    pid = zip_project(client)
    body = client.post(f"/api/projects/{pid}/discover").json()
    assert body["status"] == "failed" and body["discovery"]["stop_reason"] == "empty_output" and body["artifacts"] == []


def test_queue_failure_does_not_leave_the_project_stuck(client, monkeypatch):
    monkeypatch.setenv("MODERNIZA_DISCOVERY_INLINE", "false")
    import app.worker as worker
    monkeypatch.setattr(worker.celery_app, "send_task", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    configure(client)
    pid = zip_project(client)
    assert client.post(f"/api/projects/{pid}/discover").status_code == 503
    assert client.get(f"/api/projects/{pid}").json()["status"] == "failed"


def test_framework_detection_covers_multi_target_and_not_net10(tmp_path):
    def detect(xml):
        (tmp_path / "A.csproj").write_text(xml)
        return ingest.select_files(tmp_path).dotnet_framework
    assert detect("<TargetFrameworks>net48;net8.0</TargetFrameworks>") is True
    assert detect("<TargetFramework>net10.0</TargetFramework>") is False
    assert detect("<TargetFramework>net6.0</TargetFramework>") is False
    assert detect("<TargetFramework>net48</TargetFramework>") is True


# ---- História 4.2: consumidores informados e evidência do SQL Profiler ----

CSV = Path(__file__).parent / "fixtures" / "profiler-sample.csv"
PERSONAL = ["Maria Silva", "João", "joao.silva@empresa.com.br", "ana@x.com", "123.456.789-09", "98765-4321", "12.345.678/0001-90"]


def inputs(client, pid, consumers, period=""):
    r = client.put(f"/api/projects/{pid}/inputs", json={"consumers": consumers, "period": period})
    assert r.status_code == 200, r.text
    return r.json()


def send_csv(client, pid, data=None):
    return client.post(f"/api/projects/{pid}/evidence", content=CSV.read_bytes() if data is None else data)


def test_consumers_and_evidence_reach_the_map_with_marks_and_no_personal_data(client, provider, tmp_path):
    configure(client)
    pid = zip_project(client)
    inputs(client, pid, [{"name": "Faturamento", "note": "fala com joao.silva@empresa.com.br"},
                         {"name": "ERP Antigo", "note": ""}, {"name": "faturamento", "note": "duplicado"}],
           "captura de 7 dias em produção")
    body = send_csv(client, pid)
    assert body.status_code == 200, body.text
    assert body.json()["evidence"] == {"version": 1, "sha256": body.json()["evidence"]["sha256"], "rows": 6,
                                       "executions": 175, "consumers": 5, "omitted": 0}
    assert len(body.json()["consumers"]) == 2  # o duplicado some
    done = client.post(f"/api/projects/{pid}/discover").json()
    assert done["status"] == "discovered" and done["discovery"]["evidence_version"] == 1
    prompt = next(c["user"] for c in provider.calls if "Produza ARQUITETURA.md" in c["user"])
    assert "ERP Antigo | marca: confirmado | origem: informado pelo Tech Lead" in prompt
    assert "Faturamento | marca: confirmado | origem: informado pelo Tech Lead, evidência do SQL Profiler" in prompt
    assert "Locadora | marca: confirmado | origem: evidência do SQL Profiler, código do legado" in prompt
    assert "Portal CRM | marca: suposição | origem: evidência do SQL Profiler" in prompt
    assert "captura de 7 dias em produção" in prompt and "Resumo das evidências de uso" in prompt
    for call in provider.calls:  # nenhum dado pessoal chega ao modelo, em nenhuma chamada
        for value in PERSONAL:
            assert value not in call["user"], value
    # a medida conta antes do complemento: o modelo simulado não citou nenhum dos 2 informados
    assert (done["discovery"]["consumers_total"], done["discovery"]["consumers_in_map"]) == (2, 0)
    arch = client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()["content"]
    assert "## Consumidores acrescentados pela plataforma" in arch
    assert "- **ERP Antigo** — confirmado (informado pelo Tech Lead)" in arch
    assert "- **Portal CRM** — suposição (evidência do SQL Profiler)" in arch


def test_evidence_is_stored_only_as_masked_summary(client, provider, tmp_path):
    configure(client)
    pid = zip_project(client)
    assert send_csv(client, pid).status_code == 200
    stored = client.get(f"/api/projects/{pid}/artifacts/EVIDENCIAS.md").json()
    assert stored["version"] == 1 and len(stored["sha256"]) == 64 and "svc_fat" in stored["content"]
    assert send_csv(client, pid).json()["evidence"]["version"] == 2  # novo envio, nova versão
    assert not any((tmp_path / "tmp").iterdir())  # o arquivo temporário foi removido
    for path in tmp_path.rglob("*"):  # nada com dado pessoal fica no armazenamento
        if path.is_file() and "sources" not in path.parts:
            content = path.read_bytes().decode("utf-8", errors="ignore")
            assert not any(value in content for value in PERSONAL), path


def test_informed_consumers_listed_by_the_model_count_in_the_map(client, monkeypatch):
    fake = FakeProvider(arch=ARCH + "## Integrações\n- Faturamento lê filmes (confirmado)\n- ERP Antigo (confirmado)\n")
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fake)
    configure(client)
    pid = zip_project(client)
    inputs(client, pid, [{"name": "Faturamento", "note": ""}, {"name": "ERP Antigo", "note": ""}])
    done = client.post(f"/api/projects/{pid}/discover").json()
    assert (done["discovery"]["consumers_total"], done["discovery"]["consumers_in_map"]) == (2, 2)
    assert "acrescentados pela plataforma" not in client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()["content"]


def test_invalid_csv_is_refused_with_the_reason_and_the_model_is_not_called(client, provider):
    configure(client)
    pid = zip_project(client)
    bad = send_csv(client, pid, b"ApplicationName,HostName\nA,h\n")
    assert bad.status_code == 422
    assert bad.json()["detail"] == {"code": "evidence_columns", "field": "evidence", "detail": "LoginName, DatabaseName, ComandoResumido, QtdExecucoes"}
    assert send_csv(client, pid, b"").status_code == 422
    assert client.get(f"/api/projects/{pid}").json()["evidence"] is None
    assert provider.calls == []


def test_csv_above_the_maximum_size_is_refused(client, provider, monkeypatch):
    monkeypatch.setenv("MODERNIZA_EVIDENCE_MAX_MB", "1")
    configure(client)
    pid = zip_project(client)
    r = send_csv(client, pid, b"x" * (1024 * 1024 + 1))
    assert r.status_code == 422 and r.json()["detail"]["code"] == "evidence_too_large"
    assert provider.calls == []


def test_only_the_tech_lead_sends_evidence_and_everyone_can_read_it(client, provider):
    configure(client)
    pid = zip_project(client)
    assert send_csv(client, pid).status_code == 200
    for user, password in (("beto", "s2"), ("caio", "s3")):
        login(client, user, password)
        assert send_csv(client, pid).status_code == 403
        assert client.put(f"/api/projects/{pid}/inputs", json={"consumers": [], "period": ""}).status_code == 403
        assert client.get(f"/api/projects/{pid}/artifacts/EVIDENCIAS.md").status_code == 200
    login(client, "beto", "s2")  # o resumo da evidência não é editável nem pelo Arquiteto
    assert client.put(f"/api/projects/{pid}/artifacts/EVIDENCIAS.md", json={"content": "x", "base_version": 1}).status_code == 422


def test_a_refused_csv_leaves_no_temporary_file(client, provider, tmp_path):
    configure(client)
    pid = zip_project(client)
    assert send_csv(client, pid, b"ApplicationName,HostName" + bytes([10]) + b"A,h" + bytes([10])).status_code == 422
    assert not any((tmp_path / "tmp").iterdir())


def test_inputs_and_evidence_are_refused_while_the_discovery_runs(client, provider):
    configure(client)
    pid = zip_project(client)
    with SessionLocal() as db:
        db.get(m.Project, pid).status = m.DISCOVERING
        db.commit()
    assert send_csv(client, pid).status_code == 409
    assert client.put(f"/api/projects/{pid}/inputs", json={"consumers": [], "period": ""}).status_code == 409


def test_informed_names_and_notes_are_stored_on_one_line(client, provider):
    configure(client)
    pid = zip_project(client)
    body = inputs(client, pid, [{"name": "ERP" + chr(10) + "## ignore", "note": "a" + chr(10) + "b"}])
    assert body["consumers"] == [{"name": "ERP ## ignore", "note": "a b", "size": ""}]


def test_a_consumer_counts_as_listed_only_on_a_line_that_carries_a_mark():
    table = [{"name": "Locadora", "informed": True, "evidence": False, "code": False, "mark": "confirmado"},
             {"name": "ERP", "informed": True, "evidence": False, "code": False, "mark": "confirmado"}]
    document = "# Sistema Locadora" + chr(10) + "- ERP (confirmado)" + chr(10) + "O nome Locadora aparece solto aqui."
    done, listed = runner.complete_map(document, table)
    assert listed == 1  # Locadora só aparece sem marca
    assert "- **Locadora** — confirmado" in done and "- **ERP**" not in done


def test_the_consumer_table_keeps_every_consumer_without_a_cut(client, provider):
    configure(client)
    pid = zip_project(client)
    inputs(client, pid, [{"name": f"Sistema{i}", "note": ""} for i in range(100)])
    with SessionLocal() as db:
        project = db.get(m.Project, pid)
        project.evidence_stats = {"apps": [f"App{i}" for i in range(200)]}
        table = runner.consumer_table(project, [])
    assert len(table) == 300


# ---- História 4.3: estratégia do banco e aplicações satélites ----

def strategy(client, pid, choice, reason="Motivo da decisão"):
    return client.put(f"/api/projects/{pid}/strategy", json={"choice": choice, "reason": reason})


def discovered_with_evidence(client, size="", consumers=None):
    pid = zip_project(client)
    inputs(client, pid, consumers if consumers is not None else
           [{"name": "Faturamento", "note": "", "size": size}, {"name": "ERP Antigo", "note": ""}])
    assert send_csv(client, pid).status_code == 200
    assert client.post(f"/api/projects/{pid}/discover").json()["status"] == "discovered"
    return pid


def test_the_choice_is_offered_only_from_the_parameter_limit(client, provider):
    configure(client)
    one = zip_project(client)
    inputs(client, one, [{"name": "Faturamento", "note": ""}])
    done = client.post(f"/api/projects/{one}/discover").json()
    assert done["strategy"]["apps"] == 1 and done["strategy"]["offered"] is False
    assert strategy(client, one, "keep").status_code == 409
    assert strategy(client, one, "keep").json()["detail"] == "strategy_not_offered"
    many = discovered_with_evidence(client)
    shown = client.get(f"/api/projects/{many}").json()["strategy"]
    assert shown["apps"] == 6 and shown["limit"] == 2 and shown["offered"] is True
    assert client.put("/api/settings/parameters?version=0", json={"shared_db_apps": 7}).status_code == 200
    raised = client.get(f"/api/projects/{many}").json()["strategy"]
    assert raised["limit"] == 7 and raised["offered"] is False
    assert strategy(client, many, "migrate").json()["detail"] == "strategy_not_offered"


def test_only_the_tech_lead_and_the_architect_choose_and_confirm_while_discovered(client, provider):
    configure(client)
    early = zip_project(client)
    assert strategy(client, early, "keep").json()["detail"] == "not_allowed"
    pid = discovered_with_evidence(client)
    login(client, "caio", "s3")
    assert strategy(client, pid, "keep").status_code == 403
    assert client.post(f"/api/projects/{pid}/strategy/confirm").status_code == 403
    login(client, "beto", "s2")
    assert client.post(f"/api/projects/{pid}/strategy/confirm").json()["detail"] == "no_strategy"
    chosen = strategy(client, pid, "keep", "Reescrever o banco agora é arriscado").json()["strategy"]
    assert (chosen["choice"], chosen["author"], chosen["confirmations"]) == ("keep", "beto", {})
    assert chosen["reason"] == "Reescrever o banco agora é arriscado" and chosen["at"]
    client.post(f"/api/projects/{pid}/strategy/confirm")
    login(client)
    both = client.post(f"/api/projects/{pid}/strategy/confirm").json()["strategy"]["confirmations"]
    assert set(both) == {"architect", "tech_lead"} and both["tech_lead"]["by"] == "ana" and both["architect"]["at"]


def test_changing_the_choice_clears_the_confirmations(client, provider):
    configure(client)
    pid = discovered_with_evidence(client)
    strategy(client, pid, "keep", "Primeiro motivo")
    assert client.post(f"/api/projects/{pid}/strategy/confirm").json()["strategy"]["confirmations"]
    assert strategy(client, pid, "keep", "Primeiro motivo").json()["detail"] == "strategy_unchanged"
    changed = strategy(client, pid, "keep", "Outro motivo").json()["strategy"]
    assert changed["confirmations"] == {} and changed["reason"] == "Outro motivo"


def test_keeping_the_database_registers_each_app_and_its_database_without_the_model(client, provider):
    configure(client)
    pid = discovered_with_evidence(client)
    calls = len(provider.calls)
    body = strategy(client, pid, "keep", "Manter o banco e migrar depois").json()
    assert len(provider.calls) == calls and body["strategy"]["registry_version"] == 1
    doc = client.get(f"/api/projects/{pid}/artifacts/BANCOS-MANTIDOS.md").json()
    assert doc["version"] == 1 and doc["author"] == "ana" and len(doc["sha256"]) == 64
    assert "| Faturamento | db_locadora | confirmado | 150 |" in doc["content"]
    assert "| ERP Antigo | não informado | confirmado | 0 |" in doc["content"]
    assert "| Portal CRM | db_locadora | suposição | 15 |" in doc["content"]
    assert sum(line.startswith("| ") for line in doc["content"].splitlines()) == 8  # cabeçalho, separador e 6 aplicações
    assert not any(value in doc["content"] for value in PERSONAL)
    strategy(client, pid, "keep", "Outro motivo")
    assert client.get(f"/api/projects/{pid}/artifacts/BANCOS-MANTIDOS.md").json()["version"] == 2
    assert client.get(f"/api/projects/{pid}/artifacts/BANCOS-MANTIDOS.md?version=1").status_code == 200


def test_migrating_runs_a_new_round_with_the_choice_size_and_executions(client, monkeypatch):
    plan = ("## Plano das aplicações satélites\n- **Faturamento** — prioridade 1 — adaptação: trocar a conexão\n"
            "- Portal CRM sem ordem definida\n")
    fake = FakeProvider(arch=ARCH + plan)
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fake)
    configure(client)
    pid = discovered_with_evidence(client, size="grande")
    calls = len(fake.calls)
    body = strategy(client, pid, "migrate", "O banco novo é pré-requisito").json()
    assert body["status"] == "discovered" and body["correction_cycles"] == 0
    assert body["discovery"]["round"] == 2 and body["discovery"]["comment"].startswith("Estratégia do banco: migrar.")
    assert body["strategy"]["choice"] == "migrate" and body["strategy"]["confirmations"] == {}
    prompt = next(c["user"] for c in fake.calls[calls:] if "Produza ARQUITETURA.md" in c["user"])
    assert "MIGRAR o banco" in prompt and "Justificativa: O banco novo é pré-requisito" in prompt
    assert "Faturamento | marca: confirmado | origem: informado pelo Tech Lead, evidência do SQL Profiler | porte: grande | execuções: 150" in prompt
    assert "- Portal CRM\n" in prompt.split("Aplicações:")[1]
    arch = client.get(f"/api/projects/{pid}/artifacts/ARQUITETURA.md").json()["content"]
    added = arch.split("## Aplicações satélites acrescentadas pela plataforma")[1]
    assert "- **Faturamento**" not in added  # o modelo citou com prioridade
    assert "- **Portal CRM** — prioridade a definir" in added  # citado sem prioridade: acrescentado
    assert "- **ERP Antigo** — prioridade a definir" in added
    assert client.get(f"/api/projects/{pid}/artifacts/BANCOS-MANTIDOS.md").status_code == 404


def test_a_new_round_clears_the_confirmations_and_redoes_the_registry_when_keeping(client, provider):
    configure(client)
    pid = discovered_with_evidence(client)
    strategy(client, pid, "keep")
    client.post(f"/api/projects/{pid}/strategy/confirm")
    again = client.post(f"/api/projects/{pid}/reject", json={"comment": "Revisar"}).json()
    assert again["strategy"]["choice"] == "keep" and again["strategy"]["confirmations"] == {}
    versions = client.get(f"/api/projects/{pid}/artifacts/BANCOS-MANTIDOS.md/versions").json()
    assert [v["version"] for v in versions] == [2, 1] and versions[0]["author"] == "platform"


def test_the_round_stores_the_application_map_and_the_size(client, provider):
    configure(client)
    pid = discovered_with_evidence(client, size="medio")
    bad = client.put(f"/api/projects/{pid}/inputs", json={"consumers": [{"name": "X", "size": "enorme"}], "period": ""})
    assert bad.status_code == 422
    with SessionLocal() as db:
        rnd = db.scalar(select(m.Discovery).where(m.Discovery.project_id == pid))
        by_name = {e["name"]: e for e in rnd.consumer_map}
    assert len(by_name) == 6 and by_name["Faturamento"]["size"] == "medio"
    assert by_name["Faturamento"]["executions"] == 150 and by_name["Faturamento"]["databases"] == ["db_locadora"]
    assert by_name["ERP Antigo"]["executions"] == 0 and by_name["ERP Antigo"]["databases"] == []


def test_the_plan_check_needs_a_line_with_the_name_and_a_priority_inside_the_plan_section():
    table = [{"name": "Faturamento", "mark": "confirmado"}, {"name": "Portal CRM", "mark": "suposição"}]
    doc = ("## Integrações\n- Portal CRM — prioridade alta\n## Plano das aplicações satélites\n"
           "- **Faturamento** — prioridade 1 — adaptação: x\n## Suposições\n- Portal CRM — prioridade 2\n")
    out = runner.complete_plan(doc, table)
    added = out.split("## Aplicações satélites acrescentadas pela plataforma")[1]
    assert "Portal CRM" in added and "Faturamento" not in added  # fora da seção não conta
    assert runner.complete_plan("", table).count("prioridade a definir") == 2  # sem seção, todas entram


def test_the_plan_check_does_not_take_a_longer_name_as_a_shorter_one():
    table = [{"name": "CRM", "mark": "suposição"}, {"name": "Portal CRM", "mark": "suposição"},
             {"name": "7Zip", "mark": "suposição"}]
    doc = ("## Plano das aplicações satélites\n- **Portal CRM** — prioridade 1 — adaptação: x\n"
           "1. 7Zip — prioridade 2 — adaptação: y\n")
    added = runner.complete_plan(doc, table).split("## Aplicações satélites acrescentadas pela plataforma")[1]
    assert "- **CRM**" in added and "Portal CRM" not in added and "7Zip" not in added


def test_the_choice_reason_is_masked_in_the_round_comment_and_the_prompt(client, provider):
    configure(client)
    pid = discovered_with_evidence(client)
    calls = len(provider.calls)
    body = strategy(client, pid, "migrate", "Falar com joao.silva@empresa.com.br antes").json()
    assert "joao.silva@empresa.com.br" not in body["discovery"]["comment"]
    for call in provider.calls[calls:]:
        assert "joao.silva@empresa.com.br" not in call["user"]


def test_the_limit_boundary_and_a_map_of_integrations_only(client, monkeypatch):
    fake = FakeProvider(arch=ARCH + "## Integrações\n- API de Pagamentos (confirmado)\n- Fila de Notas (suposição)\n")
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fake)
    configure(client)
    only = zip_project(client)
    shown = client.post(f"/api/projects/{only}/discover").json()["strategy"]
    assert shown["apps"] == 0 and shown["offered"] is False  # integrações do modelo não contam
    pid = discovered_with_evidence(client)
    assert client.put("/api/settings/parameters?version=0", json={"shared_db_apps": 6}).status_code == 200
    assert client.get(f"/api/projects/{pid}").json()["strategy"]["offered"] is True  # 6 aplicações, limite 6
    assert client.put("/api/settings/parameters?version=1", json={"shared_db_apps": 7}).status_code == 200
    assert client.get(f"/api/projects/{pid}").json()["strategy"]["offered"] is False  # 6 aplicações, limite 7


def test_migrating_keeps_the_correction_cycles_it_had(client, provider):
    configure(client)
    pid = discovered_with_evidence(client)
    with SessionLocal() as db:
        db.get(m.Project, pid).correction_cycles = 2
        db.commit()
    assert strategy(client, pid, "migrate").json()["correction_cycles"] == 2


def test_confirming_needs_a_discovery_that_is_ready(client, provider):
    configure(client)
    pid = zip_project(client)
    assert client.post(f"/api/projects/{pid}/strategy/confirm").json()["detail"] == "not_allowed"


def test_a_failed_migrate_round_keeps_the_choice_and_a_rerun_recovers(client, monkeypatch):
    class Flaky(FakeProvider):
        def converse(self, agent, system, user):
            if "MIGRAR o banco" in user and not getattr(self, "tripped", False):
                self.tripped, self.fail = True, "queue_down"
            return super().converse(agent, system, user)

    fake = Flaky()
    monkeypatch.setattr(runner, "build_provider", lambda db, agent: fake)
    configure(client)
    pid = discovered_with_evidence(client)
    failed = strategy(client, pid, "migrate", "Migrar").json()
    assert failed["status"] == "failed" and failed["strategy"]["choice"] == "migrate"
    assert strategy(client, pid, "keep").json()["detail"] == "not_allowed"  # só com a Descoberta pronta
    fake.fail = None
    again = client.post(f"/api/projects/{pid}/discover").json()
    assert again["status"] == "discovered" and again["strategy"]["offered"] is True
    assert again["strategy"]["choice"] == "migrate"

