"""Consumidores informados, evidências do SQL Profiler e a medida do mapa (E04, história 4.2)."""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("discovery_project", sa.Column("consumers", sa.JSON(), nullable=True))
    op.add_column("discovery_project", sa.Column("evidence_period", sa.String(200), nullable=False, server_default=""))
    op.add_column("discovery_project", sa.Column("evidence_stats", sa.JSON(), nullable=True))
    op.add_column("discovery_round", sa.Column("consumers_total", sa.Integer(), nullable=True))
    op.add_column("discovery_round", sa.Column("consumers_in_map", sa.Integer(), nullable=True))
    op.add_column("discovery_round", sa.Column("evidence_version", sa.Integer(), nullable=True))


def downgrade() -> None:
    for column in ("evidence_version", "consumers_in_map", "consumers_total"):
        op.drop_column("discovery_round", column)
    for column in ("evidence_stats", "evidence_period", "consumers"):
        op.drop_column("discovery_project", column)
