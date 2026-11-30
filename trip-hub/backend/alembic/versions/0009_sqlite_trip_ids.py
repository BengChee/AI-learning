"""Prevent SQLite trip-ID reuse while preserving legacy orphan records.

Revision ID: 0009
Revises: 0008
"""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def _rebuild_trips(*, autoincrement: bool) -> None:
    if op.get_bind().exec_driver_sql("PRAGMA foreign_keys").scalar_one():
        raise RuntimeError("SQLite trip migration requires a separate foreign-keys-off connection")
    with op.batch_alter_table(
        "trips", recreate="always", table_kwargs={"sqlite_autoincrement": autoincrement}
    ):
        pass


def upgrade() -> None:
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        return
    high_water = connection.exec_driver_sql(
        """
        SELECT COALESCE(MAX(trip_id), 0) FROM (
            SELECT id AS trip_id FROM trips
            UNION ALL SELECT trip_id FROM places
            UNION ALL SELECT trip_id FROM bookings
            UNION ALL SELECT trip_id FROM expenses
            UNION ALL SELECT trip_id FROM import_runs
        )
        """
    ).scalar_one()
    _rebuild_trips(autoincrement=True)
    # Reserve orphan-referenced IDs without attaching, deleting or rewriting their rows.
    updated = connection.exec_driver_sql(
        "UPDATE sqlite_sequence SET seq = ? WHERE name = 'trips'", (high_water,)
    )
    if updated.rowcount == 0:
        connection.exec_driver_sql(
            "INSERT INTO sqlite_sequence (name, seq) VALUES ('trips', ?)", (high_water,)
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "sqlite":
        _rebuild_trips(autoincrement=False)
