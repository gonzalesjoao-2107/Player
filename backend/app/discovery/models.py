from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.identity.models import utcnow

# Estados mínimos da Descoberta. A máquina de estados completa é do E02.
CREATED, DISCOVERING, DISCOVERED, STOPPED, FAILED = "created", "discovering", "discovered", "stopped", "failed"


class Project(Base):
    __tablename__ = "discovery_project"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    source_kind: Mapped[str] = mapped_column(String(8))  # git | zip
    repo_url: Mapped[str] = mapped_column(String(2048), default="")
    branch: Mapped[str] = mapped_column(String(255), default="")
    token_enc: Mapped[str | None] = mapped_column(Text, nullable=True)  # Fernet; nunca devolvido (INV-9)
    volumetry: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Consumidores do banco que o Tech Lead conhece: [{name, note}] (E04-REQ-09).
    consumers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    evidence_period: Mapped[str] = mapped_column(String(200), default="")
    evidence_stats: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # do último CSV resumido
    db_strategy: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # escolha, justificativa e confirmações (4.3)
    status: Mapped[str] = mapped_column(String(16), default=CREATED)
    source_ready: Mapped[bool] = mapped_column(default=False)
    # Ciclos de correção (INV-6) pertencem à Construção; a rejeição da Descoberta não os soma (INV-31).
    correction_cycles: Mapped[int] = mapped_column(default=0)
    created_by: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Discovery(Base):
    """Uma rodada da Descoberta. A rejeição com comentário abre uma nova rodada."""

    __tablename__ = "discovery_round"
    __table_args__ = (UniqueConstraint("project_id", "round"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("discovery_project.id", ondelete="CASCADE"), index=True)
    round: Mapped[int]
    status: Mapped[str] = mapped_column(String(16), default=DISCOVERING)
    comment: Mapped[str] = mapped_column(Text, default="")
    agent_version: Mapped[int] = mapped_column(default=0)
    parameters_version: Mapped[int] = mapped_column(default=0)
    stop_reason: Mapped[str] = mapped_column(String(32), default="")
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    rules_total: Mapped[int | None] = mapped_column(nullable=True)
    rules_linked: Mapped[int | None] = mapped_column(nullable=True)
    skipped_files: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Medida do OKR-4: consumidores informados e quantos o modelo listou no mapa (antes do complemento).
    consumers_total: Mapped[int | None] = mapped_column(nullable=True)
    consumers_in_map: Mapped[int | None] = mapped_column(nullable=True)
    evidence_version: Mapped[int | None] = mapped_column(nullable=True)
    consumer_map: Mapped[list | None] = mapped_column(JSON, nullable=True)  # aplicações do mapa da rodada (4.3)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ArtifactVersion(Base):
    __tablename__ = "discovery_artifact"
    __table_args__ = (UniqueConstraint("project_id", "name", "version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("discovery_project.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(32))
    version: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    author: Mapped[str] = mapped_column(String(64))
    discovery_id: Mapped[int | None] = mapped_column(ForeignKey("discovery_round.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UsageRecord(Base):
    __tablename__ = "discovery_usage"

    id: Mapped[int] = mapped_column(primary_key=True)
    discovery_id: Mapped[int] = mapped_column(ForeignKey("discovery_round.id", ondelete="CASCADE"), index=True)
    agent_key: Mapped[str] = mapped_column(String(16))
    model_id: Mapped[str] = mapped_column(String(2048))
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    price_in_usd: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)  # por mil tokens
    price_out_usd: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    usd_brl: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    cost_brl: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
