import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.deps import get_geocoder, get_llm
from app.main import app
from app.providers.llm import LLMError, StructuredLLM
from app.providers.nominatim import GeoCandidate


class FakeGeocoder:
    def __init__(self, results: list[GeoCandidate]) -> None:
        self.results = results

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        return self.results


class RoutedBackend:
    """Replies by looking at the prompt, so call order does not matter."""

    model = "routed-fake"

    def __init__(self, extractions: dict[str, list[dict[str, Any]]], same: bool = False) -> None:
        self._extractions = extractions
        self._same = same

    async def complete(self, messages: list[dict[str, str]]) -> Any:
        from app.providers.llm import Completion, Usage

        user = messages[1]["content"]
        if user.startswith("A: "):
            body: dict[str, Any] = {"same": self._same}
        elif user in self._extractions:
            body = {"places": self._extractions[user]}
        else:
            raise LLMError("unexpected prompt")
        return Completion(
            text=json.dumps(body),
            usage=Usage(model=self.model, prompt_tokens=10, completion_tokens=5),
        )


def place(name: str, day: int | None = None) -> dict[str, Any]:
    return {"name": name, "mention": name, "city": "Paris", "day": day, "confidence": 0.9}


TOWER = GeoCandidate(provider_id="n/1", display_name="Eiffel Tower", lat=48.8584, lng=2.2945)
SYDNEY = GeoCandidate(
    provider_id="syd",
    display_name="Central Station, Sydney",
    lat=-33.88,
    lng=151.21,
    importance=0.5,
)
AMS = GeoCandidate(
    provider_id="ams",
    display_name="Central Station, Amsterdam",
    lat=52.38,
    lng=4.90,
    importance=0.5,
)


@pytest.fixture
def trip_id(client: TestClient) -> int:
    return int(client.post("/trips", json={"name": "Paris"}).json()["id"])


def override(backend: RoutedBackend, results: list[GeoCandidate]) -> None:
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend, max_retries=0)
    app.dependency_overrides[get_geocoder] = lambda: FakeGeocoder(results)


@pytest.fixture(autouse=True)
def _reset() -> Iterator[None]:
    yield
    app.dependency_overrides.pop(get_llm, None)
    app.dependency_overrides.pop(get_geocoder, None)


def test_import_merges_saves_and_records_run(client: TestClient, trip_id: int) -> None:
    override(
        RoutedBackend({"one": [place("Eiffel Tower", 1)], "two": [place("Eiffel Tower", 2)]}),
        [TOWER],
    )

    response = client.post(
        f"/trips/{trip_id}/import",
        json={"sources": [{"label": "blog", "text": "one"}, {"label": "friend", "text": "two"}]},
    )

    assert response.status_code == 201
    body = response.json()
    assert len(body["places"]) == 1
    saved = body["places"][0]
    assert saved["status"] == "ok" and saved["day_conflict"] is True
    assert [p["source_id"] for p in saved["provenance"]] == ["blog", "friend"]
    assert body["run"]["sources_count"] == 2 and body["run"]["tokens"] == 30
    assert client.get(f"/trips/{trip_id}/places").json()[0]["id"] == saved["id"]


def test_ambiguous_place_can_be_resolved(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({"one": [place("Central Station")]}), [AMS, SYDNEY])
    imported = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]}).json()
    flagged = imported["places"][0]
    assert flagged["status"] == "needs_review" and flagged["lat"] is None

    bad = client.post(
        f"/trips/{trip_id}/places/{flagged['id']}/resolve", json={"provider_id": "nope"}
    )
    assert bad.status_code == 422
    good = client.post(
        f"/trips/{trip_id}/places/{flagged['id']}/resolve", json={"provider_id": "syd"}
    )
    assert good.json()["status"] == "ok" and good.json()["lat"] == pytest.approx(-33.88)


def test_failed_source_is_reported_not_fatal(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({"good": [place("Eiffel Tower")]}), [TOWER])
    body = client.post(
        f"/trips/{trip_id}/import",
        json={"sources": [{"label": "ok", "text": "good"}, {"label": "broken", "text": "unknown"}]},
    ).json()
    assert body["run"]["failed_sources"] == ["broken"]
    assert len(body["places"]) == 1


def test_import_unknown_trip_and_empty_sources(client: TestClient, trip_id: int) -> None:
    assert client.post("/trips/999/import", json={"sources": [{"text": "x"}]}).status_code == 404
    assert client.post(f"/trips/{trip_id}/import", json={"sources": []}).status_code == 422


def test_delete_place(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    saved = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]}).json()[
        "places"
    ][0]
    assert client.delete(f"/trips/{trip_id}/places/{saved['id']}").status_code == 204
    assert client.get(f"/trips/{trip_id}/places").json() == []
