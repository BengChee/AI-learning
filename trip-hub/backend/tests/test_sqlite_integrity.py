import os
import subprocess
import sys
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import (
    Connection,
    Engine,
    MetaData,
    Table,
    create_engine,
    event,
    inspect,
    select,
    text,
)
from sqlalchemy.orm import Session

from alembic import command
from app.config import settings
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.place import Place
from app.models.trip import Trip
from app.seed import seed_demo

PRESERVED_TABLES = ("trips", "places", "bookings", "expenses", "import_runs", "seed_state")

Snapshot = dict[str, tuple[list[str], list[tuple[object, ...]]]]


def _snapshot(connection: Connection, columns: dict[str, list[str]] | None = None) -> Snapshot:
    """Rows per table read through reflection, optionally limited to earlier columns."""
    metadata = MetaData()
    snapshot: Snapshot = {}
    for name in PRESERVED_TABLES:
        table = Table(name, metadata, autoload_with=connection)
        names = columns[name] if columns else [column.name for column in table.columns]
        rows = [tuple(row) for row in connection.execute(select(*(table.c[n] for n in names)))]
        snapshot[name] = (names, rows)
    return snapshot


def _columns(snapshot: Snapshot) -> dict[str, list[str]]:
    return {name: names for name, (names, _rows) in snapshot.items()}


def test_native_engine_rejects_orphans_on_new_connections(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            """
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db import Base, engine
from app.models.place import Place
from app.models.trip import Trip

Base.metadata.create_all(engine)
for _ in range(2):
    with Session(engine) as db:
        db.add(Place(trip_id=999, name="Missing parent", status="ok"))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
        else:
            raise AssertionError("Native connection accepted an orphan place")
    engine.dispose()
""",
        ],
        env={**os.environ, "DATABASE_URL": f"sqlite:///{tmp_path / 'native.db'}"},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("keep_trip", [True, False])
def test_migration_preserves_rows_and_reserves_orphan_ids(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keep_trip: bool
) -> None:
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "0008")
    # Deliberately reproduce a legacy connection without foreign-key enforcement.
    engine = create_engine(url)
    try:
        with Session(engine) as db:
            assert seed_demo(db)
            db.add_all(
                [
                    Place(trip_id=100, name="Preserve orphan place", status="ok"),
                    Booking(trip_id=101, type="hotel", provider="Preserve orphan booking"),
                    Expense(
                        trip_id=102,
                        description="Preserve orphan expense",
                        category="food",
                        amount=10,
                        currency="EUR",
                    ),
                ]
            )
            # Raw SQL: the ORM model already has columns added after revision 0008.
            db.execute(
                text(
                    "INSERT INTO import_runs (user_id, trip_id, created_at, model, sources_count,"
                    " places_count, llm_calls, tokens, latency_ms, failed_sources)"
                    " VALUES ('default', 103, '2026-01-01', '', 1, 1, 0, 0, 0, '[]')"
                )
            )
            db.commit()
            if not keep_trip:
                db.delete(db.scalars(select(Trip)).one())
                db.commit()
        with engine.connect() as connection:
            before = _snapshot(connection)
            violations = connection.exec_driver_sql("PRAGMA foreign_key_check").all()

        command.upgrade(config, "head")

        with engine.connect() as connection:
            assert _snapshot(connection, _columns(before)) == before
            assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == violations
            assert {index["name"] for index in inspect(connection).get_indexes("trips")} == {
                "ix_trips_user_id"
            }
        with Session(engine) as db:
            added = Trip(name="New after migration")
            db.add(added)
            db.commit()
            new_id = added.id
            assert new_id > 103
            db.delete(added)
            db.commit()
            replacement = Trip(name="New after deletion")
            db.add(replacement)
            db.commit()
            assert replacement.id > new_id
            db.delete(replacement)
            db.commit()

        command.downgrade(config, "0008")
        command.upgrade(config, "head")
        with engine.connect() as connection:
            assert _snapshot(connection, _columns(before)) == before
            assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == violations
    finally:
        engine.dispose()


def test_failed_table_rebuild_rolls_back_schema_and_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{tmp_path / 'rollback.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "0008")
    engine = create_engine(url)
    try:
        with Session(engine) as db:
            assert seed_demo(db)
        with engine.connect() as connection:
            tables = inspect(connection).get_table_names()
            before = _snapshot(connection)

        def fail_after_drop(
            _connection: object,
            _cursor: object,
            statement: str,
            _parameters: object,
            _context: object,
            _executemany: bool,
        ) -> None:
            if statement.strip().upper() == "DROP TABLE TRIPS":
                raise RuntimeError("Injected rebuild failure")

        event.listen(Engine, "after_cursor_execute", fail_after_drop)
        try:
            with pytest.raises(RuntimeError, match="Injected rebuild failure"):
                command.upgrade(config, "head")
        finally:
            event.remove(Engine, "after_cursor_execute", fail_after_drop)

        with engine.connect() as connection:
            assert inspect(connection).get_table_names() == tables
            assert (
                connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
                == "0008"
            )
            assert _snapshot(connection) == before
        command.upgrade(config, "head")
    finally:
        engine.dispose()
