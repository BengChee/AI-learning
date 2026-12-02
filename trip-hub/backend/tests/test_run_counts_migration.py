from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from alembic import command
from app.config import settings
from app.models.place import ImportRun
from app.schemas.place_api import ImportRunRead


def test_run_count_migration_keeps_existing_runs_readable_with_unknown_split(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"sqlite:///{tmp_path / 'counts.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "0010")
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            # Raw SQL: the ORM model already has the columns this migration adds.
            connection.execute(
                text(
                    "INSERT INTO trips (id, user_id, name, home_currency, created_at)"
                    " VALUES (1, 'default', 'Paris', 'EUR', '2026-01-01')"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO import_runs (user_id, trip_id, created_at, model, sources_count,"
                    " places_count, llm_calls, tokens, latency_ms, failed_sources)"
                    " VALUES ('default', 1, '2026-01-01', 'm', 2, 4, 2, 30, 1.5, '[]')"
                )
            )

        command.upgrade(config, "head")

        with Session(engine) as db:
            run = ImportRunRead.model_validate(db.scalars(select(ImportRun)).one())
        assert (run.places_count, run.new_places_count, run.matched_places_count) == (4, None, None)

        command.downgrade(config, "0010")
        with engine.connect() as connection:
            assert connection.execute(text("SELECT places_count FROM import_runs")).all() == [(4,)]
        command.upgrade(config, "head")
    finally:
        engine.dispose()
