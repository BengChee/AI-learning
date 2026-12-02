"""Record how many places each import run added versus matched to saved places.

Existing runs keep null counts: the split was not recorded when they were imported.

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("import_runs", sa.Column("new_places_count", sa.Integer, nullable=True))
    op.add_column("import_runs", sa.Column("matched_places_count", sa.Integer, nullable=True))


def downgrade() -> None:
    op.drop_column("import_runs", "matched_places_count")
    op.drop_column("import_runs", "new_places_count")
