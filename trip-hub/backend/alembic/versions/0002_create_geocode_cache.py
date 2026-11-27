"""create geocode_cache

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "geocode_cache",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("cache_key", sa.String(400), nullable=False),
        sa.Column("results_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_geocode_cache_cache_key", "geocode_cache", ["cache_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_geocode_cache_cache_key", table_name="geocode_cache")
    op.drop_table("geocode_cache")
