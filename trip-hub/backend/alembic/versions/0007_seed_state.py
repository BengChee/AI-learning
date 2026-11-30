"""Remember first-start demo initialization independently of deletable trips."""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("seed_state", sa.Column("user_id", sa.String(64), primary_key=True))


def downgrade() -> None:
    op.drop_table("seed_state")
