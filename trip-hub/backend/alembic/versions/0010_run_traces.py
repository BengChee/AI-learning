"""Store per-step import run traces; earlier runs are marked unavailable.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "import_runs",
        sa.Column("trace_status", sa.String(20), nullable=False, server_default="unavailable"),
    )
    op.create_table(
        "run_trace_steps",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "run_id",
            sa.Integer,
            sa.ForeignKey("import_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("stage", sa.String(20), nullable=False),
        sa.Column("subject", sa.String(300), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error", sa.Text),
        sa.Column("prompt", sa.JSON, nullable=False),
        sa.Column("attempts", sa.JSON, nullable=False),
        sa.Column("output", sa.JSON),
        sa.Column("usage", sa.JSON),
    )
    op.create_index("ix_run_trace_steps_run_id", "run_trace_steps", ["run_id"])


def downgrade() -> None:
    op.drop_table("run_trace_steps")
    op.drop_column("import_runs", "trace_status")
