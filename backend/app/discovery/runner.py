"""Agente de Descoberta: lê o legado, chama o modelo e grava ARQUITETURA.md e HISTORIAS.md."""
import re
from decimal import Decimal
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.configuration.bedrock import BedrockProvider, ModelProvider, ProviderError
from app.configuration.models import Revision
from app.configuration.schemas import AgentConfig, AwsConfig, Parameters
from app.discovery import evidence as ev
from app.discovery import models as m
from app.discovery.ingest import select_files
from app.discovery.store import ArtifactStore
from app.discovery.usage import LimitReached, Meter

ARCH, STORIES = "ARQUITETURA.md", "HISTORIAS.md"
MAX_SKIPPED_LISTED = 200
MAX_CUT_IN_PROMPT = 30
MAX_CUT_IN_DOC = 50
CUT_NOTE = "\n\n## Arquivos fora do contexto\n\nEstes arquivos do legado não foram lidos pelo agente:\n\n"
RULE = re.compile(r"\bRN-\d{3,}\b")
DOTNET_NOTE = ("\n\n## Plataforma alvo\n\nO legado é .NET Framework. A plataforma alvo é o .NET 10 "
               "(regra da plataforma, INV-32).\n")

ARCH_INSTRUCTIONS = """Produza ARQUITETURA.md em Markdown, em português, com estas seções:
## Stack atual
## Módulos
## Integrações e aplicações que usam o banco (mapa de dependências: marque cada item como "confirmado" ou "suposição")
## Regras de negócio (uma por linha, numeradas RN-001, RN-002, ...)
## Banco alvo (escolha, justificativa e tabela De -> Para; omita se o legado não tem banco)
## Arquitetura alvo
## Suposições
Se receber a seção "Consumidores do banco", liste na seção de integrações cada consumidor dela com a marca \
recebida, sem mudar a marca, e use o resumo de evidências para dizer quem consome o banco e quanto. Os consumidores \
que você achar no código também entram, com a marca que você justificar.
Responda só com o documento, sem introdução nem despedida. Baseie-se só nos arquivos recebidos. O que não está nos arquivos é "suposição". Se o legado é .NET Framework, \
proponha o .NET 10 como plataforma alvo."""

STORIES_INSTRUCTIONS = """A partir de ARQUITETURA.md, produza HISTORIAS.md em Markdown, em português. Cada história \
começa com "### História N — título" e tem a linha "Regras: RN-001, RN-002" com as regras RN-xxx que ela cobre. \
Cada regra RN-xxx de ARQUITETURA.md deve aparecer em pelo menos uma história, e toda história cita ao menos uma regra. \nResponda só com o documento, sem introdução nem despedida."""


def clean_document(text: str) -> str:
    """Remove a cerca de código (```markdown ... ```) com que alguns modelos embrulham o documento."""
    text = text.strip()
    match = re.fullmatch(r"```[A-Za-z]*\n(.*)\n```", text, flags=re.DOTALL)
    return match.group(1).strip() if match else text


def revision(db: Session, key: str, version: int) -> Revision | None:
    return db.scalar(select(Revision).where(Revision.key == key, Revision.version == version))


def build_provider(db: Session, agent: AgentConfig) -> ModelProvider:
    row = db.scalar(select(Revision).where(Revision.key == "aws").order_by(Revision.version.desc()).limit(1))
    if row is None:
        raise ProviderError("configure_aws")
    return BedrockProvider(AwsConfig.model_validate(row.value), agent.region)


def latest(db: Session, project_id: int, name: str) -> m.ArtifactVersion | None:
    return db.scalar(select(m.ArtifactVersion).where(
        m.ArtifactVersion.project_id == project_id, m.ArtifactVersion.name == name,
    ).order_by(m.ArtifactVersion.version.desc()).limit(1))


def save_artifact(db: Session, store: ArtifactStore, project_id: int, name: str, content: str,
                  author: str, discovery_id: int | None, commit: bool = True) -> m.ArtifactVersion:
    previous = latest(db, project_id, name)
    row = m.ArtifactVersion(project_id=project_id, name=name, version=(previous.version if previous else 0) + 1,
                            sha256=store.put(content.encode()), author=author, discovery_id=discovery_id)
    db.add(row)
    if commit:
        db.commit()
    else:
        db.flush()
    return row


def legacy_context(files: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"=== {path} ===\n{text}" for path, text in files)


def previous_context(db: Session, store: ArtifactStore, project: m.Project, discovery: m.Discovery) -> str:
    if discovery.round == 1:
        return ""
    rounds = db.scalars(select(m.Discovery).where(
        m.Discovery.project_id == project.id, m.Discovery.round < discovery.round,
    ).order_by(m.Discovery.round)).all()
    if discovery.comment:
        parts = ["Esta é uma nova rodada. Responda ao comentário do aprovador sem perder o que já estava certo.",
                 f"Comentário do aprovador: {mask_name(discovery.comment)}"]
    else:
        parts = ["Esta é uma nova tentativa depois de uma rodada que não terminou. Refaça os documentos."]
    parts += [f"Comentário anterior (rodada {r.round}): {mask_name(r.comment)}" for r in rounds if r.comment]
    for name in (ARCH, STORIES):
        version = latest(db, project.id, name)
        if version:
            parts.append(f"Versão anterior de {name}:\n{store.get(version.sha256).decode()}")
    return "\n\n".join(parts)


def volumetry_text(project: m.Project) -> str:
    if project.volumetry:
        return "Volumetria informada pelo Tech Lead (use na escolha do banco alvo): " + mask_name(str(project.volumetry))
    return ("O Tech Lead não informou a volumetria. Estime-a a partir do código e marque a estimativa "
            "como suposição.")


MARKS = ("confirmado", "suposição", "suposicao")
ADDED_NOTE = ("\n\n## Consumidores acrescentados pela plataforma\n\nEstes consumidores não apareceram no mapa "
              "gerado pelo agente:\n\n")
ORIGINS = {"informed": "informado pelo Tech Lead", "evidence": "evidência do SQL Profiler", "code": "código do legado"}
SIZE_LABELS = {"pequeno": "pequeno", "medio": "médio", "grande": "grande"}
REGISTRY = "BANCOS-MANTIDOS.md"
LIST_MARKER = re.compile(r"^[\s|#>*_-]*(?:\d+[.)]\s+)?[\s*_]*")
PLAN_HEAD = "## Plano das aplicações satélites"
PLAN_ADDED = ("\n\n## Aplicações satélites acrescentadas pela plataforma\n\nO plano gerado pelo agente não citou "
              "estas aplicações:\n\n")


def mask_name(text: str) -> str:
    return ev.mask_identity(text.strip())


def consumer_table(project: m.Project, files: list[tuple[str, str]], assume_code: bool = False) -> list[dict]:
    """Marca cada consumidor em código (INV-13): confirmado se o Tech Lead informou ou se está na evidência e no código."""
    code = "\n".join(text for _, text in files).casefold()
    table: dict[str, dict] = {}
    for item in project.consumers or []:
        name = mask_name(item["name"])
        if not name:
            continue
        table.setdefault(name.casefold(), {"name": name, "informed": True, "evidence": False,
                                           "size": item.get("size", "")})
    stats = project.evidence_stats or {}
    for name in stats.get("apps", []):
        entry = table.setdefault(name.casefold(), {"name": name, "informed": False, "evidence": True, "size": ""})
        entry["evidence"] = True
    app_stats = {k.casefold(): v for k, v in stats.get("app_stats", {}).items()}
    for key, entry in table.items():
        found = app_stats.get(key, {})
        entry["executions"], entry["databases"] = found.get("executions", 0), found.get("databases", [])
        entry["code"] = assume_code or (len(key) >= 3 and key in code)
        entry["mark"] = "confirmado" if entry["informed"] or (entry["evidence"] and entry["code"]) else "suposição"
    return list(table.values())


def origins(entry: dict) -> str:
    return ", ".join(ORIGINS[k] for k in ("informed", "evidence", "code") if entry[k]) or "-"


def consumers_text(project: m.Project, table: list[dict], evidence_text: str) -> str:
    parts = []
    if project.evidence_period:
        parts.append(f"Período da captura da evidência, informado pelo Tech Lead: {mask_name(project.evidence_period)}")
    if table:
        notes = {mask_name(i["name"]).casefold(): mask_name(i.get("note", "")) for i in project.consumers or []}
        lines = []
        for entry in table:
            note = notes.get(entry["name"].casefold())
            lines.append(f"- {entry['name']} | marca: {entry['mark']} | origem: {origins(entry)}"
                         + (f" | porte: {SIZE_LABELS[entry['size']]}" if entry["size"] in SIZE_LABELS else "")
                         + (f" | execuções: {entry['executions']}" if entry["executions"] else "")
                         + (f" | nota: {note}" if note else ""))
        parts.append("Consumidores do banco (a marca foi definida pela plataforma):\n" + "\n".join(lines))
    if evidence_text:
        parts.append("Resumo das evidências de uso (já mascarado):\n" + evidence_text)
    return "\n\n".join(parts)


def complete_map(architecture: str, table: list[dict]) -> tuple[str, int]:
    """Devolve o documento com os consumidores que o modelo omitiu e quantos informados ele listou."""
    lines = architecture.casefold().splitlines()
    # Listado = uma linha com o nome e uma marca (INV-13); o nome solto em outra seção não conta.
    missing = [e for e in table if not any(e["name"].casefold() in line and any(mark in line for mark in MARKS)
                                           for line in lines)]
    listed = sum(1 for e in table if e["informed"] and e not in missing)
    if missing:
        architecture += ADDED_NOTE + "\n".join(
            f"- **{e['name']}** — {e['mark']} ({origins(e)})" for e in missing) + "\n"
    return architecture, listed


def strategy_text(project: m.Project, table: list[dict]) -> str:
    """Quando a escolha é migrar, pede ao modelo o plano das satélites (INV-14)."""
    strategy = project.db_strategy or {}
    if strategy.get("choice") != "migrate" or not table:
        return ""
    apps = "\n".join(f"- {e['name']}" for e in table)
    return (f"Estratégia do banco decidida pelo Tech Lead e pelo Arquiteto: MIGRAR o banco. "
            f"Justificativa: {mask_name(strategy.get('reason', ''))}\n"
            f'Acrescente a seção "{PLAN_HEAD}" com uma linha para cada aplicação abaixo, no formato '
            '"- **<nome>** — prioridade <N> — adaptação: <texto>". Prioridade 1 é a primeira a modernizar; '
            "considere as execuções e o porte. A aplicação principal do legado pode ter \"adaptação: nenhuma\".\n"
            f"Aplicações:\n{apps}")


def plan_section(architecture: str) -> list[str]:
    head, lines, found = PLAN_HEAD.casefold(), [], False
    for line in architecture.splitlines():
        if found and line.startswith("## "):
            break
        if found:
            lines.append(line)
        elif line.casefold().startswith(head):
            found = True
    return lines


def starts_with_name(line: str, name: str) -> bool:
    """A linha do plano começa pelo nome (depois de marcador de lista, negrito ou barra de tabela), sem prefixo de outro nome."""
    text, name = LIST_MARKER.sub("", line), name.casefold()
    return text.startswith(name) and not text[len(name):len(name) + 1].isalnum()


def complete_plan(architecture: str, table: list[dict]) -> str:
    """Acrescenta ao plano as aplicações que o modelo não citou: uma linha com o nome e a prioridade (INV-14)."""
    section = [line.casefold() for line in plan_section(architecture)]
    missing = [e for e in table if not any(starts_with_name(line, e["name"]) and "prioridade" in line
                                           for line in section)]
    if missing:
        architecture += PLAN_ADDED + "\n".join(
            f"- **{e['name']}** — prioridade a definir — adaptação: a detalhar ({e['mark']})" for e in missing) + "\n"
    return architecture


def cell(text: str) -> str:
    return " ".join(str(text).replace("|", "/").split())


def render_registry(project: m.Project, consumer_map: list[dict]) -> str:
    """Registro das aplicações e do banco que cada uma usa, quando o banco legado é mantido (INV-23)."""
    strategy = project.db_strategy or {}
    lines = ["# Bancos mantidos e aplicações envolvidas", "",
             "Estratégia: manter o banco legado e migrá-lo depois.",
             f"Justificativa: {cell(mask_name(strategy.get('reason', '')))}",
             f"Registrado por {strategy.get('author', '-')} em {strategy.get('at', '-')}.", "",
             "| Aplicação | Banco | Marca | Execuções |", "| --- | --- | --- | --- |"]
    for e in consumer_map:
        lines.append(f"| {cell(e['name'])} | {cell(', '.join(e.get('databases') or []) or 'não informado')} "
                     f"| {e['mark']} | {e.get('executions', 0)} |")
    return "\n".join(lines) + "\n"


def finish(db: Session, project: m.Project, discovery: m.Discovery, status: str, reason: str = "",
           detail: dict | None = None) -> None:
    discovery.status, discovery.stop_reason, discovery.detail = status, reason, detail
    project.status = {m.DISCOVERED: m.DISCOVERED, m.STOPPED: m.STOPPED}.get(status, m.FAILED)
    db.commit()


def run_discovery(db: Session, project_id: int, discovery_id: int, store: ArtifactStore, source_dir: Path,
                  provider: ModelProvider | None = None) -> None:
    try:
        _run(db, project_id, discovery_id, store, source_dir, provider)
    except Exception:
        # Nunca deixar a rodada presa em "discovering".
        db.rollback()
        finish(db, db.get(m.Project, project_id), db.get(m.Discovery, discovery_id), m.FAILED, "internal")
        raise


def _run(db: Session, project_id: int, discovery_id: int, store: ArtifactStore, source_dir: Path,
         provider: ModelProvider | None) -> None:
    project, discovery = db.get(m.Project, project_id), db.get(m.Discovery, discovery_id)
    agent_row = revision(db, "discovery", discovery.agent_version)
    params_row = revision(db, "parameters", discovery.parameters_version)
    agent = AgentConfig.model_validate(agent_row.value)
    params = Parameters.model_validate(params_row.value) if params_row else Parameters()
    meter = Meter(db, discovery.id, agent, params)
    try:
        provider = provider or build_provider(db, agent)
        evidence_row = latest(db, project.id, ev.EVIDENCE_NAME)
        evidence_text = store.get(evidence_row.sha256).decode() if evidence_row else ""
        base = [volumetry_text(project), previous_context(db, store, project, discovery)]
        # A tabela final precisa do código lido; aqui só reserva o espaço dela no orçamento.
        reserve = consumer_table(project, [], assume_code=True)
        extra = "\n\n".join(filter(None, base + [consumers_text(project, reserve, evidence_text),
                                                  strategy_text(project, reserve)]))
        # O texto do legado cabe no contexto que sobra do limite de tokens (aprox. 3 bytes por token),
        # depois de descontar a volumetria e o histórico de rodadas anteriores.
        budget = max(0, (agent.token_limit - 2 * agent.max_tokens) * 3 - len(extra.encode()))
        selection = select_files(source_dir, budget)
        discovery.skipped_files = selection.skipped[:MAX_SKIPPED_LISTED]
        db.commit()
        if not selection.files:
            # Sem texto do legado dentro do contexto, o modelo só inventaria.
            return finish(db, project, discovery, m.FAILED, "no_source_files")
        cut = [s for s in selection.skipped if not s.endswith("(tipo ignorado)")]
        omitted = ("Arquivos do legado que ficaram de fora do contexto (não afirme nada sobre eles): "
                   + "; ".join(cut[:MAX_CUT_IN_PROMPT]) + (f"; e mais {len(cut) - MAX_CUT_IN_PROMPT}"
                                                            if len(cut) > MAX_CUT_IN_PROMPT else "")) if cut else ""
        table = consumer_table(project, selection.files)
        discovery.evidence_version = evidence_row.version if evidence_row else None
        known = "\n\n".join(filter(None, base + [consumers_text(project, table, evidence_text),
                                                  strategy_text(project, table)]))
        context = "\n\n".join(filter(None, [known, omitted, legacy_context(selection.files)]))

        meter.check()
        arch = provider.converse(agent, agent.system_prompt, f"{ARCH_INSTRUCTIONS}\n\n{context}")
        meter.record("discovery", arch)
        if arch["stop_reason"] == "max_tokens":
            return finish(db, project, discovery, m.FAILED, "output_truncated")
        meter.check()
        architecture = clean_document(arch["text"])
        if not architecture:
            return finish(db, project, discovery, m.FAILED, "empty_output")
        if selection.dotnet_framework and ".NET 10" not in architecture:
            architecture += DOTNET_NOTE
        architecture, listed = complete_map(architecture, table)
        if (project.db_strategy or {}).get("choice") == "migrate":
            architecture = complete_plan(architecture, table)
        if cut:
            architecture += CUT_NOTE + "\n".join(f"- {s}" for s in cut[:MAX_CUT_IN_DOC]) + (
                f"\n- … e mais {len(cut) - MAX_CUT_IN_DOC}" if len(cut) > MAX_CUT_IN_DOC else "") + "\n"
        stories_call = provider.converse(
            agent, agent.system_prompt, f"{STORIES_INSTRUCTIONS}\n\nARQUITETURA.md:\n{architecture}")
        meter.record("discovery", stories_call)
        if stories_call["stop_reason"] == "max_tokens":
            return finish(db, project, discovery, m.FAILED, "output_truncated")
        stories = clean_document(stories_call["text"])
        if not stories:
            return finish(db, project, discovery, m.FAILED, "empty_output")
    except LimitReached as stop:
        limits = {"tokens": agent.token_limit, "cost_brl": str(agent.cost_limit_brl)}
        return finish(db, project, discovery, m.STOPPED, f"limit_{stop.limit}",
                      {"consumed": stop.consumed, "limits": limits})
    except ProviderError as exc:
        return finish(db, project, discovery, m.FAILED, str(exc))
    rules = set(RULE.findall(architecture))
    discovery.rules_total, discovery.rules_linked = len(rules), len(rules & set(RULE.findall(stories)))
    discovery.consumers_total, discovery.consumers_in_map = sum(1 for e in table if e["informed"]), listed
    discovery.consumer_map = table
    # Os dois documentos entram na mesma transação: ou ficam os dois, ou nenhum.
    save_artifact(db, store, project.id, ARCH, architecture, "agent:discovery", discovery.id, commit=False)
    save_artifact(db, store, project.id, STORIES, stories, "agent:discovery", discovery.id, commit=False)
    if (project.db_strategy or {}).get("choice") == "keep":  # sem modelo: o registro sai do mapa da rodada
        save_artifact(db, store, project.id, REGISTRY, render_registry(project, table), "platform", discovery.id,
                      commit=False)
    db.commit()
    consumed = meter.consumed()
    # A segunda chamada pode passar do limite: o teto confere antes de cada chamada, não durante.
    over = consumed["tokens"] >= agent.token_limit or (
        consumed["cost_brl"] is not None and Decimal(consumed["cost_brl"]) >= agent.cost_limit_brl)
    finish(db, project, discovery, m.DISCOVERED, "", {"consumed": consumed, "over_limit": over})


def require_agent(db: Session) -> Revision:
    row = db.scalar(select(Revision).where(Revision.key == "discovery").order_by(Revision.version.desc()).limit(1))
    if row is None:
        raise HTTPException(409, "configure_agent")
    return row
