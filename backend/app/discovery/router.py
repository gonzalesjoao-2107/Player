import os
import tempfile
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.config import get_settings
from app.configuration.router import SettingsRoute, current
from app.configuration.schemas import Parameters
from app.db import get_db
from app.discovery import crypto, evidence, ingest, runner
from app.discovery import models as m
from app.discovery.store import ArtifactStore, LocalArtifactStore
from app.identity.deps import require_roles
from app.identity.models import Role, User, utcnow

router = APIRouter(prefix="/api/projects", tags=["discovery"], route_class=SettingsRoute)
Db = Annotated[Session, Depends(get_db)]
Lead = Annotated[User, Depends(require_roles(Role.TECH_LEAD))]
Approver = Annotated[User, Depends(require_roles(Role.TECH_LEAD, Role.ARCHITECT))]
Viewer = Annotated[User, Depends(require_roles(Role.TECH_LEAD, Role.ARCHITECT, Role.MANAGER))]
ARTIFACTS = (runner.ARCH, runner.STORIES)
ArtifactName = Literal["ARQUITETURA.md", "HISTORIAS.md"]
ReadName = Literal["ARQUITETURA.md", "HISTORIAS.md", "EVIDENCIAS.md", "BANCOS-MANTIDOS.md"]


def get_store() -> ArtifactStore:
    return LocalArtifactStore(Path(get_settings().data_dir) / "artifacts")


def source_dir(project_id: int) -> Path:
    return Path(get_settings().data_dir) / "sources" / str(project_id)


Store = Annotated[ArtifactStore, Depends(get_store)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Volumetry(Strict):
    transactions_per_second: float | None = Field(None, ge=0)
    records: str = Field("", max_length=2000)
    growth: str = Field("", max_length=2000)
    query_patterns: str = Field("", max_length=2000)


class ProjectIn(Strict):
    name: str = Field(min_length=1, max_length=120)
    source_kind: Literal["git", "zip"]
    repo_url: str = Field("", max_length=2048)
    branch: str = Field("", max_length=255, pattern=r"^[A-Za-z0-9._/-]*$")
    token: str | None = Field(None, min_length=1, max_length=512)
    volumetry: Volumetry | None = None


class ConsumerIn(Strict):
    name: str = Field(min_length=1, max_length=120)
    note: str = Field("", max_length=300)
    size: Literal["", "pequeno", "medio", "grande"] = ""


class InputsIn(Strict):
    consumers: list[ConsumerIn] = Field(max_length=100)
    period: str = Field("", max_length=200)


class StrategyIn(Strict):
    choice: Literal["keep", "migrate"]
    reason: str = Field(min_length=1, max_length=1000)


class RejectIn(Strict):
    comment: str = Field(min_length=1, max_length=5000)


class EditIn(Strict):
    content: str = Field(min_length=1, max_length=500_000)
    base_version: int = Field(ge=1)


def project_or_404(db: Session, project_id: int) -> m.Project:
    project = db.get(m.Project, project_id)
    if project is None:
        raise HTTPException(404, "not_found")
    return project


def last_round(db: Session, project_id: int) -> m.Discovery | None:
    return db.scalar(select(m.Discovery).where(m.Discovery.project_id == project_id)
                     .order_by(m.Discovery.round.desc()).limit(1))


def usage_total(db: Session, discovery_id: int) -> dict:
    rows = db.scalars(select(m.UsageRecord).where(m.UsageRecord.discovery_id == discovery_id)).all()
    priced = [r.cost_brl for r in rows if r.cost_brl is not None]
    return {"calls": len(rows), "input_tokens": sum(r.input_tokens for r in rows),
            "output_tokens": sum(r.output_tokens for r in rows),
            "cost_brl": str(sum(priced)) if priced else None}


def evidence_info(db: Session, p: m.Project) -> dict | None:
    version = runner.latest(db, p.id, evidence.EVIDENCE_NAME)
    if version is None or not p.evidence_stats:
        return None
    return {"version": version.version, "sha256": version.sha256, **{
        k: p.evidence_stats.get(k) for k in ("rows", "executions", "consumers", "omitted")}}


def shared_limit(db: Session) -> int:
    row = current(db, "parameters")
    return (Parameters.model_validate(row.value) if row else Parameters()).shared_db_apps


def strategy_info(db: Session, p: m.Project) -> dict:
    """Escolha do banco (INV-21): oferecida quando as aplicações do mapa chegam ao limite dos parâmetros."""
    rnd = last_round(db, p.id)
    apps, limit = len(rnd.consumer_map or []) if rnd else 0, shared_limit(db)
    saved = p.db_strategy or {}
    registry = runner.latest(db, p.id, runner.REGISTRY)
    return {"offered": apps >= limit, "limit": limit, "apps": apps, "choice": saved.get("choice"),
            "reason": saved.get("reason", ""), "author": saved.get("author"), "at": saved.get("at"),
            "confirmations": saved.get("confirmations", {}),
            "registry_version": registry.version if registry and saved.get("choice") == "keep" else None}


def summary(db: Session, p: m.Project) -> dict:
    rnd = last_round(db, p.id)
    return {
        "strategy": strategy_info(db, p),
        "id": p.id, "name": p.name, "source_kind": p.source_kind, "repo_url": p.repo_url, "branch": p.branch,
        "has_token": p.token_enc is not None, "volumetry": p.volumetry, "status": p.status,
        "consumers": p.consumers or [], "evidence_period": p.evidence_period,
        "evidence": evidence_info(db, p),
        "source_ready": p.source_ready, "correction_cycles": p.correction_cycles,
        "created_by": p.created_by, "created_at": p.created_at,
        "discovery": None if rnd is None else {
            "id": rnd.id, "round": rnd.round, "status": rnd.status, "comment": rnd.comment,
            "stop_reason": rnd.stop_reason, "detail": rnd.detail, "rules_total": rnd.rules_total,
            "rules_linked": rnd.rules_linked, "skipped_files": rnd.skipped_files or [],
            "consumers_total": rnd.consumers_total, "consumers_in_map": rnd.consumers_in_map,
            "evidence_version": rnd.evidence_version,
            "agent_version": rnd.agent_version, "parameters_version": rnd.parameters_version,
            "usage": usage_total(db, rnd.id)},
        "artifacts": [{"name": n, "version": v.version, "author": v.author, "sha256": v.sha256}
                      for n in ARTIFACTS if (v := runner.latest(db, p.id, n))],
    }


@router.post("", status_code=201)
def create_project(body: ProjectIn, db: Db, user: Lead):
    if body.source_kind == "git" and not ingest.REPO_URL.match(body.repo_url):
        raise HTTPException(422, {"code": "repo_url_invalid", "field": "repo_url"})
    if body.source_kind == "zip" and (body.repo_url or body.token):
        raise HTTPException(422, {"code": "invalid", "field": "repo_url"})
    try:
        token = crypto.encrypt(body.token) if body.token else None
    except crypto.SecretError as exc:
        raise HTTPException(503, str(exc)) from exc
    project = m.Project(
        name=body.name, source_kind=body.source_kind, repo_url=body.repo_url, branch=body.branch,
        token_enc=token, volumetry=body.volumetry.model_dump(mode="json") if body.volumetry else None,
        created_by=user.username)
    db.add(project)
    db.commit()
    return summary(db, project)


@router.get("")
def list_projects(db: Db, user: Viewer):
    return [summary(db, p) for p in db.scalars(select(m.Project).order_by(m.Project.id.desc())).all()]


@router.get("/{project_id}")
def get_project(project_id: int, db: Db, user: Viewer):
    return summary(db, project_or_404(db, project_id))


def _ingest(db: Session, project: m.Project, data: bytes) -> None:
    dest = source_dir(project.id)
    try:
        if project.source_kind == "zip":
            ingest.extract_zip(data, dest)
        else:
            token = crypto.decrypt(project.token_enc) if project.token_enc else None
            ingest.clone_git(project.repo_url, project.branch, token, dest)
    except ingest.IngestError as exc:
        raise HTTPException(422, {"code": str(exc), "field": "source"}) from exc
    except crypto.SecretError as exc:
        raise HTTPException(503, str(exc)) from exc
    project.source_ready = True
    db.commit()


@router.post("/{project_id}/source")
async def add_source(project_id: int, request: Request, db: Db, user: Lead):
    project = project_or_404(db, project_id)
    if project.status == m.DISCOVERING:
        raise HTTPException(409, "running")
    data = b""
    if project.source_kind == "zip":
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > ingest.MAX_ZIP_BYTES:
            raise HTTPException(422, {"code": "zip_too_large", "field": "source"})
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > ingest.MAX_ZIP_BYTES:
                raise HTTPException(422, {"code": "zip_too_large", "field": "source"})
            chunks.append(chunk)
        data = b"".join(chunks)
    await run_in_threadpool(_ingest, db, project, data)
    return summary(db, project)


@router.put("/{project_id}/inputs")
def set_inputs(project_id: int, body: InputsIn, db: Db, user: Lead):
    """Consumidores que o Tech Lead conhece e o período da captura (E04-REQ-09)."""
    project = project_or_404(db, project_id)
    if project.status == m.DISCOVERING:
        raise HTTPException(409, "running")
    unique: dict[str, dict] = {}
    for item in body.consumers:
        name, note = " ".join(item.name.split()), " ".join(item.note.split())
        unique.setdefault(name.casefold(), {"name": name, "note": note, "size": item.size})
    project.consumers, project.evidence_period = list(unique.values()), body.period
    db.commit()
    return summary(db, project)


@router.post("/{project_id}/evidence")
async def add_evidence(project_id: int, request: Request, db: Db, store: Store, user: Lead):
    """CSV do SQL Profiler: lido em fluxo de um arquivo temporário, resumido, mascarado e descartado."""
    project = project_or_404(db, project_id)
    if project.status == m.DISCOVERING:
        raise HTTPException(409, "running")
    settings = get_settings()
    limit = settings.evidence_max_mb * 1024 * 1024
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise HTTPException(422, {"code": "evidence_too_large", "field": "evidence"})
    tmp_dir = Path(settings.data_dir) / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=tmp_dir, suffix=".csv")
    tmp, size = Path(name), 0
    try:
        with os.fdopen(handle, "wb") as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
                    raise HTTPException(422, {"code": "evidence_too_large", "field": "evidence"})
                out.write(chunk)
        try:
            result = await run_in_threadpool(evidence.parse, tmp, settings.evidence_max_consumers)
        except evidence.EvidenceError as exc:
            raise HTTPException(422, {"code": exc.code, "field": "evidence", "detail": exc.detail}) from exc
    finally:
        tmp.unlink(missing_ok=True)
    try:
        row = runner.save_artifact(db, store, project.id, evidence.EVIDENCE_NAME, evidence.render(result),
                                   user.username, None, commit=False)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "stale") from exc
    project.evidence_stats = {"rows": result.rows, "executions": result.executions, "omitted": result.omitted,
                              "consumers": len(result.consumers) + result.omitted, "apps": result.apps,
                              "app_stats": result.app_stats}  # execuções e bancos por aplicação (4.3)
    try:
        db.commit()
    except IntegrityError as exc:  # outro envio gravou a mesma versão primeiro
        db.rollback()
        raise HTTPException(409, "stale") from exc
    return summary(db, project)


def start_round(db: Session, store: ArtifactStore, project: m.Project, comment: str) -> None:
    agent = runner.require_agent(db)
    params = current(db, "parameters")
    previous = last_round(db, project.id)
    rnd = m.Discovery(project_id=project.id, round=(previous.round if previous else 0) + 1, comment=comment,
                      agent_version=agent.version, parameters_version=params.version if params else 0)
    project.status = m.DISCOVERING
    if project.db_strategy:  # a rodada nova muda o documento: as confirmações valem só para a versão que viram (INV-22)
        project.db_strategy = {**project.db_strategy, "confirmations": {}}
    db.add(rnd)
    try:
        db.commit()
    except IntegrityError as exc:  # duas chamadas ao mesmo tempo abriram a mesma rodada
        db.rollback()
        raise HTTPException(409, "running") from exc
    if get_settings().discovery_inline:
        runner.run_discovery(db, project.id, rnd.id, store, source_dir(project.id))
        return
    try:
        from app.worker import celery_app
        celery_app.send_task("moderniza.discovery.run", args=[project.id, rnd.id])
    except Exception as exc:  # fila indisponível: a rodada não pode ficar presa em "discovering"
        runner.finish(db, project, rnd, m.FAILED, "queue_unavailable")
        raise HTTPException(503, "queue_unavailable") from exc


@router.post("/{project_id}/discover")
def discover(project_id: int, db: Db, store: Store, user: Lead):
    project = project_or_404(db, project_id)
    if not project.source_ready:
        raise HTTPException(409, "no_source")
    if project.status not in (m.CREATED, m.FAILED, m.STOPPED):
        raise HTTPException(409, "not_allowed")
    start_round(db, store, project, "")
    return summary(db, project)


@router.post("/{project_id}/reject")
def reject(project_id: int, body: RejectIn, db: Db, store: Store, user: Approver):
    project = project_or_404(db, project_id)
    if project.status != m.DISCOVERED:
        raise HTTPException(409, "not_allowed")
    # Rejeitar a Descoberta não soma ciclo de correção (INV-31).
    start_round(db, store, project, body.comment)
    return summary(db, project)


@router.put("/{project_id}/strategy")
def set_strategy(project_id: int, body: StrategyIn, db: Db, store: Store, user: Approver):
    """Manter ou migrar o banco (E04-REQ-13). Manter grava o registro sem modelo; migrar roda a Descoberta de novo."""
    project = project_or_404(db, project_id)
    if project.status != m.DISCOVERED:
        raise HTTPException(409, "not_allowed")
    if not strategy_info(db, project)["offered"]:
        raise HTTPException(409, "strategy_not_offered")
    reason = " ".join(body.reason.split())
    saved = project.db_strategy or {}
    if saved.get("choice") == body.choice and saved.get("reason") == reason:
        raise HTTPException(409, "strategy_unchanged")
    project.db_strategy = {"choice": body.choice, "reason": reason, "author": user.username,
                           "at": utcnow().isoformat(timespec="seconds"), "confirmations": {}}
    rnd = last_round(db, project.id)
    if body.choice == "migrate":
        # A rodada da escolha não soma ciclo de correção, como a rejeição (INV-31).
        # O comentário vai ao prompt: a justificativa passa pela mesma máscara do restante (AD-12).
        start_round(db, store, project, f"Estratégia do banco: migrar. {runner.mask_name(reason)}")
        return summary(db, project)
    try:
        runner.save_artifact(db, store, project.id, runner.REGISTRY,
                             runner.render_registry(project, rnd.consumer_map or []), user.username, rnd.id, commit=False)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "stale") from exc
    return summary(db, project)


@router.post("/{project_id}/strategy/confirm")
def confirm_strategy(project_id: int, db: Db, user: Approver):
    """Cada aprovador confirma a escolha (INV-22); o bloqueio da aprovação sem as duas é do E03."""
    project = project_or_404(db, project_id)
    if project.status != m.DISCOVERED:
        raise HTTPException(409, "not_allowed")
    saved = project.db_strategy
    if not saved or not saved.get("choice"):
        raise HTTPException(409, "no_strategy")
    confirmations = {**saved.get("confirmations", {}),
                     user.role: {"by": user.username, "at": utcnow().isoformat(timespec="seconds")}}
    project.db_strategy = {**saved, "confirmations": confirmations}
    db.commit()
    return summary(db, project)


@router.get("/{project_id}/artifacts/{name}")
def get_artifact(project_id: int, name: ReadName, db: Db, store: Store, user: Viewer, version: int | None = None):
    project_or_404(db, project_id)
    query = select(m.ArtifactVersion).where(m.ArtifactVersion.project_id == project_id, m.ArtifactVersion.name == name)
    row = db.scalar(query.where(m.ArtifactVersion.version == version) if version else
                    query.order_by(m.ArtifactVersion.version.desc()).limit(1))
    if row is None:
        raise HTTPException(404, "not_found")
    return {"name": name, "version": row.version, "author": row.author, "sha256": row.sha256,
            "created_at": row.created_at, "content": store.get(row.sha256).decode()}


@router.get("/{project_id}/artifacts/{name}/versions")
def artifact_versions(project_id: int, name: ReadName, db: Db, user: Viewer):
    project_or_404(db, project_id)
    rows = db.scalars(select(m.ArtifactVersion).where(
        m.ArtifactVersion.project_id == project_id, m.ArtifactVersion.name == name,
    ).order_by(m.ArtifactVersion.version.desc())).all()
    return [{"version": r.version, "author": r.author, "sha256": r.sha256, "created_at": r.created_at} for r in rows]


@router.put("/{project_id}/artifacts/{name}")
def edit_artifact(project_id: int, name: ArtifactName, body: EditIn, db: Db, store: Store, user: Approver):
    project_or_404(db, project_id)
    latest = runner.latest(db, project_id, name)
    if latest is None:
        raise HTTPException(404, "not_found")
    if latest.version != body.base_version:
        raise HTTPException(409, "stale")
    try:
        row = runner.save_artifact(db, store, project_id, name, body.content, user.username, None)
    except IntegrityError as exc:  # outra edição gravou a mesma versão primeiro
        db.rollback()
        raise HTTPException(409, "stale") from exc
    return {"name": name, "version": row.version, "author": row.author, "sha256": row.sha256}


@router.get("/{project_id}/usage")
def usage(project_id: int, db: Db, user: Viewer):
    project_or_404(db, project_id)
    rows = db.execute(select(m.UsageRecord, m.Discovery.round).join(m.Discovery).where(
        m.Discovery.project_id == project_id).order_by(m.UsageRecord.id)).all()
    return [{"round": rnd, "agent": u.agent_key, "model_id": u.model_id, "input_tokens": u.input_tokens,
             "output_tokens": u.output_tokens, "usd_brl": None if u.usd_brl is None else str(u.usd_brl),
             "price_in_usd": None if u.price_in_usd is None else str(u.price_in_usd),
             "price_out_usd": None if u.price_out_usd is None else str(u.price_out_usd),
             "cost_brl": None if u.cost_brl is None else str(u.cost_brl), "created_at": u.created_at}
            for u, rnd in rows]
