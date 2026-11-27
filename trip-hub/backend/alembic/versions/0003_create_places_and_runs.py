"""create places and import_runs

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "places",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False),
        sa.Column(
            "trip_id", sa.Integer, sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(300), nullable=False),
        sa.Column("lat", sa.Float),
        sa.Column("lng", sa.Float),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("day", sa.Integer),
        sa.Column("day_conflict", sa.Boolean, nullable=False),
        sa.Column("candidates", sa.JSON, nullable=False),
        sa.Column("provenance", sa.JSON, nullable=False),
    )
    op.create_index("ix_places_user_id", "places", ["user_id"])
    op.create_index("ix_places_trip_id", "places", ["trip_id"])
    op.create_table(
        "import_runs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.String(64), nullable=False),
        sa.Column(
            "trip_id", sa.Integer, sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("sources_count", sa.Integer, nullable=False),
        sa.Column("places_count", sa.Integer, nullable=False),
        sa.Column("llm_calls", sa.Integer, nullable=False),
        sa.Column("tokens", sa.Integer, nullable=False),
        sa.Column("latency_ms", sa.Float, nullable=False),
        sa.Column("failed_sources", sa.JSON, nullable=False),
    )
    op.create_index("ix_import_runs_user_id", "import_runs", ["user_id"])
    op.create_index("ix_import_runs_trip_id", "import_runs", ["trip_id"])


def downgrade() -> None:
    op.drop_table("import_runs")
    op.drop_table("places")
