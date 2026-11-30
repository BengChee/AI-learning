"""Opt-in real Postgres/API check inside a freshly started Compose API container."""

import os
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.place import ImportRun, Place
from app.models.trip import Trip

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_COMPOSE_SMOKE") != "1",
    reason="requires running Compose API and Postgres",
)


def test_seed_and_real_postgres_cascade() -> None:
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=10) as api:
        assert api.get("/health").status_code == 200
        trips = api.get("/trips").json()
        sample = next(t for t in trips if t["name"] == "Paris weekend (sample)")
        assert len(api.get(f"/trips/{sample['id']}/places").json()) == 5
        assert len(api.get(f"/trips/{sample['id']}/bookings").json()) == 2
        assert api.get(f"/trips/{sample['id']}/expenses/summary").json()["total_home"] == 690
        assert api.get(f"/trips/{sample['id']}/runs").json()["items"] == []

        name = f"Isolated cascade check {uuid4()}"
        response = api.post("/trips", json={"name": name})
        assert response.status_code == 201
        trip_id = response.json()["id"]
        try:
            with SessionLocal() as db:
                assert db.bind is not None and db.bind.dialect.name == "postgresql"
                trip = db.get(Trip, trip_id)
                assert trip is not None and trip.name == name
                db.add_all(
                    [
                        Place(trip_id=trip_id, name="Synthetic stop", status="not_found"),
                        Booking(trip_id=trip_id, type="other"),
                        Expense(
                            trip_id=trip_id,
                            description="Synthetic",
                            category="other",
                            amount=1,
                            currency="USD",
                        ),
                        ImportRun(trip_id=trip_id, sources_count=1, places_count=1),
                    ]
                )
                db.commit()
            assert api.delete(f"/trips/{trip_id}").status_code == 204
            with SessionLocal() as db:
                for model in (Place, Booking, Expense, ImportRun):
                    count = db.scalar(
                        select(func.count()).select_from(model).where(model.trip_id == trip_id)
                    )
                    assert count == 0
        finally:
            result = api.delete(f"/trips/{trip_id}")
            assert result.status_code in (204, 404)
