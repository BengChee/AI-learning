from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.orm import Session

from alembic import command
from app.config import settings
from app.db import DEFAULT_USER_ID, Base, enable_sqlite_foreign_keys, get_db
from app.main import app
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.place import ImportRun, Place
from app.models.trip import Trip
from app.seed import seed_demo


def test_seed_is_complete_and_runs_only_once_even_after_deletion() -> None:
    engine = create_engine("sqlite://")
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        assert seed_demo(db)
        assert not seed_demo(db)
        assert db.scalar(select(func.count()).select_from(Trip)) == 1
        assert db.scalar(select(func.count()).select_from(Place)) == 5
        bookings = list(db.scalars(select(Booking)))
        expenses = list(db.scalars(select(Expense)))
        assert {b.type for b in bookings} == {"flight", "hotel"}
        assert sum(b.cost or 0 for b in bookings) + sum(e.amount for e in expenses) == 690
        # Seeded content is not a fabricated LLM run.
        assert db.scalar(select(func.count()).select_from(ImportRun)) == 0
        db.execute(delete(Trip))
        db.commit()
        assert not seed_demo(db)
        assert db.scalar(select(func.count()).select_from(Trip)) == 0


def test_seed_never_adds_demo_to_existing_user_data() -> None:
    engine = create_engine("sqlite://")
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(Trip(user_id=DEFAULT_USER_ID, name="Keep my trip"))
        db.commit()
        assert not seed_demo(db)
        assert list(db.scalars(select(Trip.name))) == ["Keep my trip"]
        db.execute(delete(Trip))
        db.commit()
        assert not seed_demo(db)


def test_seed_expense_summary_matches_hand_calculation(client: TestClient) -> None:
    for db in app.dependency_overrides[get_db]():
        seed_demo(db)
    trip_id = client.get("/trips").json()[0]["id"]
    response = client.get(f"/trips/{trip_id}/expenses/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_home"] == 690
    assert data["by_category"] == {
        "transport": 180,
        "lodging": 420,
        "activities": 50,
        "food": 40,
    }


def test_migrations_and_seed_on_fresh_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    engine = create_engine(url)
    enable_sqlite_foreign_keys(engine)
    try:
        with Session(engine) as db:
            assert seed_demo(db)
            assert len(list(db.scalars(select(Place)))) == 5
        command.downgrade(config, "0006")
        command.upgrade(config, "head")
        with Session(engine) as db:
            assert not seed_demo(db)
    finally:
        engine.dispose()
