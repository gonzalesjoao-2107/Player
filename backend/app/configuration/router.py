from datetime import timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.configuration.bedrock import BedrockProvider, ModelProvider, ProviderError
from app.configuration.models import Revision
from app.configuration.schemas import AGENTS, AgentConfig, AgentKey, AwsConfig, Parameters, Region
from app.db import get_db
from app.identity.deps import require_roles
from app.identity.models import Role, User


REASONS = {"role_account_mismatch", "token_limit", "guardrail_pair", "threshold_order",
           "missing_exchange", "duplicate_model"}


class SettingsRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                # Não devolver o valor de campos desconhecidos/credenciais acidentais.
                first = exc.errors()[0]
                field = ".".join(str(k) for k in first["loc"][1:])
                # Só as regras do próprio servidor (ValueError dos validadores) viram motivo.
                reason = str(first["msg"]).removeprefix("Value error, ") if first["type"] == "value_error" else ""
                if reason not in REASONS:
                    reason = "invalid"
                raise HTTPException(422, {"code": reason, "field": field}) from exc
            except ProviderError as exc:
                raise HTTPException(502, str(exc)) from exc

        return handle


router = APIRouter(prefix="/api/settings", tags=["settings"], route_class=SettingsRoute)
Db = Annotated[Session, Depends(get_db)]
Lead = Annotated[User, Depends(require_roles(Role.TECH_LEAD))]
Editor = Annotated[User, Depends(require_roles(Role.TECH_LEAD, Role.MANAGER))]
Version = Annotated[int, Query(ge=0)]


def current(db: Session, key: str) -> Revision | None:
    return db.scalar(select(Revision).where(Revision.key == key).order_by(Revision.version.desc()).limit(1))


def snapshot(row: Revision | None, default=None) -> dict:
    if row is None:
        return {"version": 0, "value": default}
    return {"version": row.version, "value": row.value, "author": row.author,
            "created_at": row.created_at.replace(tzinfo=timezone.utc) if not row.created_at.tzinfo else row.created_at}


def save(db: Session, key: str, version: int, body, user: User):
    previous = current(db, key)
    if version != (previous.version if previous else 0):
        raise HTTPException(409, "stale")
    value = body.model_dump(mode="json")
    if previous and value == previous.value:
        return snapshot(previous)
    row = Revision(key=key, version=version + 1, value=value, author=user.username)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "stale") from exc
    return snapshot(row)


@router.get("")
def settings(db: Db, user: Editor, response: Response):
    response.headers["Cache-Control"] = "no-store"
    data = {"parameters": snapshot(current(db, "parameters"), Parameters().model_dump(mode="json"))}
    if user.role == Role.TECH_LEAD:
        data["aws"] = snapshot(current(db, "aws"))
        data["agents"] = {
            key: {**snapshot(current(db, key)), "defaults": {
                "name": name, "description": description, "system_prompt": prompt, "tools": tools,
            }}
            for key, (name, description, prompt, tools) in AGENTS.items()
        }
    return data


@router.put("/aws")
def update_aws(body: AwsConfig, version: Version, db: Db, user: Lead):
    return save(db, "aws", version, body, user)


@router.put("/agents/{key}")
def update_agent(key: AgentKey, body: AgentConfig, version: Version, db: Db, user: Lead):
    if len(set(body.tools)) != len(body.tools) or not set(body.tools).issubset(AGENTS[key][3]):
        raise HTTPException(422, "tools")
    return save(db, key, version, body, user)


@router.put("/parameters")
def update_parameters(body: Parameters, version: Version, db: Db, user: Editor):
    return save(db, "parameters", version, body, user)


@router.get("/parameters/history")
def history(db: Db, user: Editor, before: int | None = Query(None, gt=0)):
    query = select(Revision).where(Revision.key == "parameters")
    if before is not None:
        query = query.where(Revision.version < before)
    rows = db.scalars(query.order_by(Revision.version.desc()).limit(21)).all()
    default = Parameters().model_dump(mode="json")
    return [{**snapshot(row), "previous": rows[i+1].value if i+1 < len(rows) else default}
            for i, row in enumerate(rows[:20])]


def provider(db: Session, version: int, region: str | None) -> ModelProvider:
    row = current(db, "aws")
    if not row:
        raise HTTPException(409, "configure_aws")
    if row.version != version:
        raise HTTPException(409, "stale")
    config = AwsConfig.model_validate(row.value)
    db.commit()  # libera a conexão antes da chamada de rede
    return BedrockProvider(config, region)


@router.get("/models")
def models(db: Db, user: Lead, aws_version: Version, region: Region | None = None):
    return provider(db, aws_version, region).catalog()


@router.post("/agents/{key}/test")
def test_agent(key: AgentKey, version: Version, aws_version: Version, db: Db, user: Lead):
    row = current(db, key)
    if not row or row.version != version:
        raise HTTPException(409, "stale")
    agent = AgentConfig.model_validate(row.value)
    return provider(db, aws_version, agent.region).probe(agent)
