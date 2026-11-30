"""Opt-in real provider walkthrough on an isolated test database, with synthetic inputs."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.pipeline.geocode import haversine_km
from app.providers.nominatim import GeoCandidate
from app.seed import STOPS

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_LIVE_WORKFLOW") != "1",
    reason="opt-in LLM, Nominatim and routing calls",
)


def test_real_import_routes_bookings_and_expenses(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "llm_cache_dir", str(tmp_path / "llm"))
    trip_id = client.post(
        "/trips",
        json={
            "name": "Synthetic Paris live check",
            "region": "Paris, France",
            "home_currency": "EUR",
        },
    ).json()["id"]
    response = client.post(
        f"/trips/{trip_id}/import",
        json={
            "sources": [
                {
                    "text": "Paris, France: Day 1 Eiffel Tower and Arc de Triomphe. Day 2 Louvre Museum, Notre-Dame Cathedral and Luxembourg Gardens."
                },
                {
                    "text": "Paris notes: Eiffel Tower; Arc de Triomphe; Louvre Museum; Notre-Dame Cathedral; Luxembourg Gardens."
                },
                {
                    "text": "Paris, France | Eiffel Tower | Arc de Triomphe | Louvre Museum | Notre-Dame Cathedral | Luxembourg Gardens"
                },
            ]
        },
    )
    assert response.status_code == 201
    result = response.json()
    assert not result["run"]["failed_sources"]
    assert len(result["places"]) == 5
    for saved in result["places"]:
        if saved["status"] == "ok":
            continue
        nearby = [
            c
            for c in saved["candidates"]
            if any(
                haversine_km(GeoCandidate.model_validate(c), lat, lng) <= 0.5
                for _, lat, lng, _ in STOPS
            )
        ]
        assert nearby, f"No reviewable Paris candidate for {saved['name']}"
        resolved = client.post(
            f"/trips/{trip_id}/places/{saved['id']}/resolve",
            json={"provider_id": nearby[0]["provider_id"]},
        )
        assert resolved.status_code == 200
    saved = client.get(f"/trips/{trip_id}/places").json()
    locations = [
        GeoCandidate(provider_id=str(p["id"]), display_name=p["name"], lat=p["lat"], lng=p["lng"])
        for p in saved
    ]
    for name, lat, lng, _ in STOPS:
        assert any(haversine_km(c, lat, lng) <= 0.5 for c in locations), name
    ids = [p["id"] for p in saved]
    routes = client.post(
        f"/trips/{trip_id}/route-recommendations", json={"place_ids": ids, "start_place_id": ids[0]}
    )
    assert routes.status_code == 200
    ranked = routes.json()
    assert ranked["orders_evaluated"] == 24 and len(ranked["routes"]) == 3
    for route in ranked["routes"]:
        legs = client.get(
            f"/trips/{trip_id}/legs", params=[("place_ids", pid) for pid in route["place_ids"]]
        )
        assert legs.status_code == 200 and len(legs.json()) == 4
        assert [leg["from_place_id"] for leg in legs.json()] == route["place_ids"][:-1]
    assert client.get(f"/trips/{trip_id}/places").json() == saved
    for text, cost in [
        (
            "Fictional Demo Air flight London to Paris, 14 May 2027, booking DEMO-FLIGHT. Total EUR 180.",
            180,
        ),
        (
            "Fictional Demo Hotel, Paris. Check-in 14 May 2027; check-out 16 May 2027. Booking DEMO-HOTEL. Total EUR 420.",
            420,
        ),
    ]:
        booking = client.post(f"/trips/{trip_id}/bookings", json={"text": text})
        assert booking.status_code == 201 and booking.json()["cost"] == cost
    manual = client.post(
        f"/trips/{trip_id}/expenses",
        json={
            "description": "Synthetic museum and lunch budget",
            "category": "activities",
            "amount": 90,
            "currency": "EUR",
        },
    )
    assert manual.status_code == 201
    assert client.get(f"/trips/{trip_id}/expenses/summary").json()["total_home"] == 690
    assert len(client.get(f"/trips/{trip_id}/runs").json()["items"]) == 1
