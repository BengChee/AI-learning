"""Persist configured API cost estimates; historical costs remain unknown."""

import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("import_runs", sa.Column("cost_usd", sa.Float, nullable=True))


def downgrade() -> None:
    op.drop_column("import_runs", "cost_usd")
