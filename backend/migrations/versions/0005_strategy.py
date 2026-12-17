"""Estratégia do banco e mapa de aplicações da rodada (E04, história 4.3)."""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("discovery_project", sa.Column("db_strategy", sa.JSON(), nullable=True))
    op.add_column("discovery_round", sa.Column("consumer_map", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("discovery_round", "consumer_map")
    op.drop_column("discovery_project", "db_strategy")
