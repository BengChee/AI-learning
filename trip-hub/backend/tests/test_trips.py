from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import get_db
from app.main import app
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.place import ImportRun, Place
from app.models.trip import Trip
from app.seed import seed_demo


def test_create_list_delete_trip(client: TestClient) -> None:
    created = client.post(
        "/trips",
        json={"name": "Japan 2027", "region": "Japan", "home_currency": "MYR"},
    )
    assert created.status_code == 201
    trip = created.json()
    assert trip["name"] == "Japan 2027"
    assert trip["home_currency"] == "MYR"

    listed = client.get("/trips")
    assert [t["id"] for t in listed.json()] == [trip["id"]]

    assert client.delete(f"/trips/{trip['id']}").status_code == 204
    assert client.get("/trips").json() == []


def test_delete_missing_trip_returns_404(client: TestClient) -> None:
    assert client.delete("/trips/999").status_code == 404


def test_rejects_end_before_start(client: TestClient) -> None:
    response = client.post(
        "/trips",
        json={"name": "Bad dates", "start_date": "2027-05-10", "end_date": "2027-05-01"},
    )
    assert response.status_code == 422


def test_rejects_bad_currency(client: TestClient) -> None:
    response = client.post("/trips", json={"name": "Bad currency", "home_currency": "usd"})
    assert response.status_code == 422


def test_delete_trip_cascades_without_touching_another_users_data(client: TestClient) -> None:
    for db in app.dependency_overrides[get_db]():
        assert seed_demo(db)
        trip_id = db.scalars(select(Trip.id)).one()
        other = Trip(user_id="other", name="Keep this trip")
        db.add(other)
        db.flush()
        other_id = other.id
        db.add_all(
            [
                ImportRun(trip_id=trip_id, sources_count=1, places_count=5),
                Place(user_id="other", trip_id=other_id, name="Keep this place", status="ok"),
                Booking(user_id="other", trip_id=other_id, type="hotel", cost=20, currency="EUR"),
                Expense(
                    user_id="other",
                    trip_id=other_id,
                    description="Keep this expense",
                    category="food",
                    amount=10,
                    currency="EUR",
                ),
                ImportRun(user_id="other", trip_id=other_id, sources_count=1, places_count=1),
            ]
        )
        db.commit()

    assert client.delete(f"/trips/{other_id}").status_code == 404
    assert client.delete(f"/trips/{trip_id}").status_code == 204
    for db in app.dependency_overrides[get_db]():
        assert db.get(Trip, trip_id) is None
        assert db.get(Trip, other_id) is not None
        for model in (Place, Booking, Expense, ImportRun):
            assert (
                db.scalar(select(func.count()).select_from(model).where(model.trip_id == trip_id))
                == 0
            )
            assert (
                db.scalar(select(func.count()).select_from(model).where(model.trip_id == other_id))
                == 1
            )


def test_new_trip_does_not_inherit_deleted_trip_places(client: TestClient) -> None:
    created = client.post("/trips", json={"name": "Old trip"}).json()
    for db in app.dependency_overrides[get_db]():
        db.add(Place(trip_id=created["id"], name="Old place", status="ok"))
        db.commit()

    assert client.delete(f"/trips/{created['id']}").status_code == 204
    replacement = client.post("/trips", json={"name": "New trip"})
    assert replacement.status_code == 201
    assert client.get(f"/trips/{replacement.json()['id']}/places").json() == []


def test_deleted_trip_id_is_not_reused(client: TestClient) -> None:
    created = client.post("/trips", json={"name": "Old trip"}).json()
    assert client.delete(f"/trips/{created['id']}").status_code == 204
    replacement = client.post("/trips", json={"name": "New trip"})
    assert replacement.status_code == 201
    assert replacement.json()["id"] > created["id"]
