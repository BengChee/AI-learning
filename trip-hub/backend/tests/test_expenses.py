from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.lib.fx import UnknownCurrency, convert
from app.main import app
from app.models.booking import Booking


def test_convert_goes_through_usd() -> None:
    rates = {"USD": 1.0, "EUR": 0.5, "JPY": 100.0}
    assert convert(10, "EUR", "JPY", rates) == pytest.approx(2000)
    assert convert(10, "usd", "usd", rates) == pytest.approx(10)


def test_unknown_currency_raises() -> None:
    with pytest.raises(UnknownCurrency):
        convert(1, "ZZZ", "USD")


def test_summary_matches_hand_calculation(client: TestClient) -> None:
    # Static rates (per USD): EUR 0.92, MYR 4.5, USD 1.
    trip_id = client.post("/trips", json={"name": "T", "home_currency": "MYR"}).json()["id"]
    session = next(app.dependency_overrides[get_db]())
    session.add_all(
        [
            Booking(
                trip_id=trip_id,
                type="flight",
                provider="Air France",
                cost=187.4,
                currency="EUR",
                start_date=date(2026, 5, 12),
            ),
            Booking(
                trip_id=trip_id,
                type="hotel",
                provider="Lumiere",
                cost=540.0,
                currency="USD",
                start_date=date(2026, 5, 12),
            ),
            Booking(trip_id=trip_id, type="hotel", provider="NoPrice"),  # ignored: no cost
        ]
    )
    session.commit()
    base = f"/trips/{trip_id}/expenses"
    for body in (
        {
            "description": "Dinner",
            "category": "food",
            "amount": 50,
            "currency": "myr",
            "date": "2026-05-12",
        },
        {
            "description": "Taxi",
            "category": "transport",
            "amount": 20,
            "currency": "USD",
            "date": "2026-05-13",
        },
        {"description": "Mystery", "category": "other", "amount": 10, "currency": "ZZZ"},
    ):
        assert client.post(base, json=body).status_code == 201

    summary = client.get(f"{base}/summary").json()

    # Flight 187.40 EUR = 187.4 / 0.92 * 4.5 = 916.63 MYR; hotel 540 USD = 2430.00 MYR.
    assert summary["total_home"] == 3486.63
    assert summary["by_category"] == {"food": 50.0, "lodging": 2430.0, "transport": 1006.63}
    assert summary["by_day"] == {"2026-05-12": 3396.63, "2026-05-13": 90.0}
    assert summary["by_currency"] == {"EUR": 187.4, "MYR": 50.0, "USD": 560.0, "ZZZ": 10.0}
    assert [i["description"] for i in summary["unconverted"]] == ["Mystery"]
    assert len(summary["items"]) == 5


def test_expense_validation_and_delete(client: TestClient) -> None:
    trip_id = client.post("/trips", json={"name": "T", "home_currency": "USD"}).json()["id"]
    base = f"/trips/{trip_id}/expenses"
    assert (
        client.post(base, json={"description": "x", "amount": -1, "currency": "USD"}).status_code
        == 422
    )
    created = client.post(base, json={"description": "x", "amount": 5, "currency": "usd"}).json()
    assert created["currency"] == "USD"
    assert client.delete(f"{base}/{created['id']}").status_code == 204
    assert client.get(base).json() == []
    assert client.get("/trips/999/expenses/summary").status_code == 404
