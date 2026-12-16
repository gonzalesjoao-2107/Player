"""Projetos, rodadas da Descoberta, artefatos versionados e uso do modelo."""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "discovery_project",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("source_kind", sa.String(8), nullable=False),
        sa.Column("repo_url", sa.String(2048), nullable=False),
        sa.Column("branch", sa.String(255), nullable=False),
        sa.Column("token_enc", sa.Text(), nullable=True),
        sa.Column("volumetry", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("source_ready", sa.Boolean(), nullable=False),
        sa.Column("correction_cycles", sa.Integer(), nullable=False),
        sa.Column("created_by", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "discovery_round",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("discovery_project.id", ondelete="CASCADE"), nullable=False),
        sa.Column("round", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("agent_version", sa.Integer(), nullable=False),
        sa.Column("parameters_version", sa.Integer(), nullable=False),
        sa.Column("stop_reason", sa.String(32), nullable=False),
        sa.Column("detail", sa.JSON(), nullable=True),
        sa.Column("rules_total", sa.Integer(), nullable=True),
        sa.Column("rules_linked", sa.Integer(), nullable=True),
        sa.Column("skipped_files", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "round"),
    )
    op.create_index("ix_discovery_round_project_id", "discovery_round", ["project_id"])
    op.create_table(
        "discovery_artifact",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project_id", sa.Integer(), sa.ForeignKey("discovery_project.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(32), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("author", sa.String(64), nullable=False),
        sa.Column("discovery_id", sa.Integer(), sa.ForeignKey("discovery_round.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("project_id", "name", "version"),
    )
    op.create_index("ix_discovery_artifact_project_id", "discovery_artifact", ["project_id"])
    op.create_table(
        "discovery_usage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("discovery_id", sa.Integer(), sa.ForeignKey("discovery_round.id", ondelete="CASCADE"), nullable=False),
        sa.Column("agent_key", sa.String(16), nullable=False),
        sa.Column("model_id", sa.String(2048), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("price_in_usd", sa.Numeric(18, 8), nullable=True),
        sa.Column("price_out_usd", sa.Numeric(18, 8), nullable=True),
        sa.Column("usd_brl", sa.Numeric(18, 8), nullable=True),
        sa.Column("cost_brl", sa.Numeric(18, 8), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_discovery_usage_discovery_id", "discovery_usage", ["discovery_id"])


def downgrade() -> None:
    op.drop_table("discovery_usage")
    op.drop_table("discovery_artifact")
    op.drop_table("discovery_round")
    op.drop_table("discovery_project")
