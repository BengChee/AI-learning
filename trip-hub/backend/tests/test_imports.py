import json
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import get_db
from app.deps import get_geocoder, get_llm
from app.main import app
from app.models.place import ImportRun, RunTraceStep
from app.models.trip import Trip
from app.providers.llm import LLMError, StructuredLLM
from app.providers.nominatim import GeoCandidate
from app.seed import seed_demo


class FakeGeocoder:
    def __init__(self, results: list[GeoCandidate]) -> None:
        self.results = results

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        return self.results


class NamedGeocoder:
    """Returns the candidates registered for the first place name found in the query."""

    def __init__(self, by_name: dict[str, list[GeoCandidate]]) -> None:
        self.by_name = by_name

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        return next((found for name, found in self.by_name.items() if name in query), [])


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


def test_run_history_paginates_and_preserves_cost_estimate(
    client: TestClient,
    trip_id: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "llm_input_usd_per_million", 2.0, raising=False)
    monkeypatch.setattr(settings, "llm_output_usd_per_million", 4.0, raising=False)
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    for _ in range(2):
        response = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]})
        assert response.status_code == 201
    page = client.get(f"/trips/{trip_id}/runs?limit=1").json()
    assert len(page["items"]) == 1
    assert page["items"][0]["cost_usd"] == pytest.approx(0.00004)
    assert page["items"][0]["created_at"]
    monkeypatch.setattr(settings, "llm_input_usd_per_million", 999)
    older = client.get(f"/trips/{trip_id}/runs?limit=1&offset={page['next_offset']}").json()
    assert older["next_offset"] is None
    assert older["items"][0]["id"] < page["items"][0]["id"]
    assert older["items"][0]["cost_usd"] == pytest.approx(0.00004)
    assert client.get(f"/trips/{trip_id}/runs?limit=101").status_code == 422


class FirstReplyInvalidBackend(RoutedBackend):
    """Answers the first extraction request with prose, then behaves like RoutedBackend."""

    def __init__(self, extractions: dict[str, list[dict[str, Any]]]) -> None:
        super().__init__(extractions)
        self.replied_invalid = False

    async def complete(self, messages: list[dict[str, str]]) -> Any:
        from app.providers.llm import Completion, Usage

        if not self.replied_invalid:
            self.replied_invalid = True
            return Completion(text="Sorry, no JSON here", usage=Usage(model=self.model))
        return await super().complete(messages)


def test_run_trace_records_extract_prompt_attempts_and_output(
    client: TestClient, trip_id: int
) -> None:
    backend = FirstReplyInvalidBackend({"one": [place("Eiffel Tower", 1)]})
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend, max_retries=1)
    app.dependency_overrides[get_geocoder] = lambda: FakeGeocoder([TOWER])
    run_id = client.post(
        f"/trips/{trip_id}/import", json={"sources": [{"label": "blog", "text": "one"}]}
    ).json()["run"]["id"]

    trace = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()

    assert trace["trace_status"] == "captured"
    [step] = [s for s in trace["steps"] if s["stage"] == "extract"]
    assert (step["stage"], step["subject"], step["status"]) == ("extract", "blog", "ok")
    assert [m["role"] for m in step["prompt"]] == ["system", "user"]
    assert step["prompt"][1]["content"] == "one"
    first, second = step["attempts"]
    assert first["reply"] == "Sorry, no JSON here" and "no JSON object" in first["error"]
    assert second["error"] is None
    assert step["output"]["places"][0]["name"] == "Eiffel Tower"


def test_run_trace_records_a_geocode_step_per_place(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({"one": [place("Eiffel Tower", 1), place("Central Station")]}), [])
    app.dependency_overrides[get_geocoder] = lambda: NamedGeocoder(
        {"Eiffel Tower": [TOWER], "Central Station": [SYDNEY, AMS]}
    )
    run_id = client.post(
        f"/trips/{trip_id}/import", json={"sources": [{"label": "blog", "text": "one"}]}
    ).json()["run"]["id"]

    steps = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()["steps"]

    tower, station = (s for s in steps if s["stage"] == "geocode")
    assert (tower["subject"], tower["status"]) == ("blog: Eiffel Tower", "ok")
    assert tower["output"]["query"] == "Eiffel Tower, Paris"
    assert tower["output"]["outcome"] == "ok"
    assert tower["output"]["chosen"]["provider_id"] == "n/1"
    assert station["output"]["outcome"] == "needs_review"
    assert station["output"]["chosen"] is None
    assert [c["provider_id"] for c in station["output"]["candidates"]] == ["syd", "ams"]
    assert (tower["prompt"], tower["attempts"], tower["usage"]) == ([], [], None)


def test_run_trace_records_merge_adjudication(client: TestClient, trip_id: int) -> None:
    override(
        RoutedBackend({"one": [place("Eiffel Tower")], "two": [place("Tour Eiffel")]}, same=True),
        [TOWER],
    )
    run_id = client.post(
        f"/trips/{trip_id}/import",
        json={"sources": [{"label": "blog", "text": "one"}, {"label": "friend", "text": "two"}]},
    ).json()["run"]["id"]

    steps = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()["steps"]

    [merge] = [s for s in steps if s["stage"] == "merge"]
    assert (merge["subject"], merge["status"]) == ("Eiffel Tower vs Tour Eiffel", "ok")
    assert merge["prompt"][1]["content"].startswith("A: Eiffel Tower")
    assert merge["attempts"] == [{"reply": '{"same": true}', "error": None}]
    assert merge["output"]["same"] is True
    assert merge["usage"]["prompt_tokens"] == 10


class AdjudicationFailsBackend(RoutedBackend):
    async def complete(self, messages: list[dict[str, str]]) -> Any:
        if messages[1]["content"].startswith("A: "):
            raise LLMError("model unavailable")
        return await super().complete(messages)


def test_run_trace_follows_pipeline_order_and_keeps_failed_adjudication(
    client: TestClient, trip_id: int
) -> None:
    override(
        AdjudicationFailsBackend({"one": [place("Eiffel Tower")], "two": [place("Tour Eiffel")]}),
        [TOWER],
    )
    run_id = client.post(
        f"/trips/{trip_id}/import",
        json={"sources": [{"label": "blog", "text": "one"}, {"label": "friend", "text": "two"}]},
    ).json()["run"]["id"]

    steps = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()["steps"]

    assert [(s["stage"], s["subject"]) for s in steps] == [
        ("extract", "blog"),
        ("geocode", "blog: Eiffel Tower"),
        ("extract", "friend"),
        ("geocode", "friend: Tour Eiffel"),
        ("merge", "Eiffel Tower vs Tour Eiffel"),
    ]
    merge = steps[-1]
    assert (merge["status"], merge["output"]) == ("failed", None)
    assert "model unavailable" in merge["error"]
    assert merge["prompt"][1]["content"].startswith("A: Eiffel Tower")


def test_run_trace_keeps_failed_source_prompt_and_error(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({}), [TOWER])
    run_id = client.post(
        f"/trips/{trip_id}/import", json={"sources": [{"label": "broken", "text": "unknown"}]}
    ).json()["run"]["id"]

    [step] = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()["steps"]

    assert (step["subject"], step["status"], step["output"]) == ("broken", "failed", None)
    assert step["prompt"][1]["content"] == "unknown"
    assert "unexpected prompt" in step["error"]
    assert step["attempts"] == [{"reply": "", "error": "unexpected prompt"}]


def test_run_trace_is_not_stored_when_capture_is_disabled(
    client: TestClient, trip_id: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "store_run_traces", False)
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    run_id = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]}).json()[
        "run"
    ]["id"]

    trace = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()

    assert trace == {"run_id": run_id, "trace_status": "disabled", "steps": []}


def test_run_trace_is_scoped_to_its_trip_and_removed_with_the_trip(
    client: TestClient, trip_id: int
) -> None:
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    run_id = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]}).json()[
        "run"
    ]["id"]
    other_trip_id = client.post("/trips", json={"name": "Rome"}).json()["id"]

    assert client.get(f"/trips/{other_trip_id}/runs/{run_id}/trace").status_code == 404
    assert client.get(f"/trips/{trip_id}/runs/999/trace").status_code == 404

    assert client.delete(f"/trips/{trip_id}").status_code == 204
    for db in app.dependency_overrides[get_db]():
        assert db.scalars(select(RunTraceStep)).all() == []


def test_deleting_a_trace_keeps_the_run_and_marks_it_deleted(
    client: TestClient, trip_id: int
) -> None:
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    run_id = client.post(f"/trips/{trip_id}/import", json={"sources": [{"text": "one"}]}).json()[
        "run"
    ]["id"]
    other_trip_id = client.post("/trips", json={"name": "Rome"}).json()["id"]

    assert client.delete(f"/trips/{other_trip_id}/runs/{run_id}/trace").status_code == 404
    response = client.delete(f"/trips/{trip_id}/runs/{run_id}/trace")

    assert response.status_code == 204
    trace = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()
    assert trace == {"run_id": run_id, "trace_status": "deleted", "steps": []}
    [run] = client.get(f"/trips/{trip_id}/runs").json()["items"]
    assert (run["id"], run["places_count"]) == (run_id, 1)
    for db in app.dependency_overrides[get_db]():
        assert db.scalars(select(RunTraceStep)).all() == []


def test_run_history_is_scoped_and_unknown_cost_is_not_zero(
    client: TestClient, trip_id: int
) -> None:
    for db in app.dependency_overrides[get_db]():
        db.add(ImportRun(trip_id=trip_id, sources_count=1, places_count=0))
        db.add(ImportRun(user_id="other", trip_id=trip_id, sources_count=1, places_count=0))
        other = Trip(user_id="other", name="Private trip")
        db.add(other)
        db.commit()
        other_id = other.id
    page = client.get(f"/trips/{trip_id}/runs").json()
    assert len(page["items"]) == 1
    assert page["items"][0]["cost_usd"] is None
    assert client.get(f"/trips/{other_id}/runs").status_code == 404
    assert client.get("/trips/999/runs").status_code == 404


LOUVRE = GeoCandidate(provider_id="n/2", display_name="Louvre", lat=48.8606, lng=2.3376)


def import_texts(client: TestClient, trip_id: int, *texts: str) -> dict[str, Any]:
    sources = [{"label": f"source {text}", "text": text} for text in texts]
    response = client.post(f"/trips/{trip_id}/import", json={"sources": sources})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def test_reimporting_a_saved_place_joins_it_instead_of_duplicating(
    client: TestClient, trip_id: int
) -> None:
    backend = RoutedBackend(
        {"first": [place("Eiffel Tower", 1)], "second": [place("Eiffel Tower"), place("Louvre")]}
    )
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend, max_retries=0)
    app.dependency_overrides[get_geocoder] = lambda: NamedGeocoder(
        {"Eiffel Tower": [TOWER], "Louvre": [LOUVRE]}
    )
    [saved] = import_texts(client, trip_id, "first")["places"]

    second = import_texts(client, trip_id, "second")["places"]

    outcomes = {p["name"]: (p["outcome"], p["id"]) for p in second}
    assert outcomes["Eiffel Tower"] == ("existing", saved["id"])
    assert outcomes["Louvre"][0] == "new"
    places = client.get(f"/trips/{trip_id}/places").json()
    assert sorted(p["name"] for p in places) == ["Eiffel Tower", "Louvre"]
    tower = next(p for p in places if p["id"] == saved["id"])
    assert [p["source_id"] for p in tower["provenance"]] == ["source first", "source second"]
    assert (tower["name"], tower["day"], tower["lat"]) == ("Eiffel Tower", 1, saved["lat"])


def test_reimport_keeps_the_users_resolved_location(client: TestClient, trip_id: int) -> None:
    override(
        RoutedBackend({"first": [place("Central Station")], "again": [place("Central Station")]}),
        [AMS, SYDNEY],
    )
    [flagged] = import_texts(client, trip_id, "first")["places"]
    client.post(f"/trips/{trip_id}/places/{flagged['id']}/resolve", json={"provider_id": "syd"})

    [again] = import_texts(client, trip_id, "again")["places"]

    assert (again["outcome"], again["id"]) == ("existing", flagged["id"])
    [saved] = client.get(f"/trips/{trip_id}/places").json()
    assert saved["status"] == "ok" and saved["lat"] == pytest.approx(-33.88)


def test_reimport_never_matches_places_in_another_trip(client: TestClient, trip_id: int) -> None:
    override(RoutedBackend({"one": [place("Eiffel Tower")]}), [TOWER])
    import_texts(client, trip_id, "one")
    other_trip_id = client.post("/trips", json={"name": "Second Paris trip"}).json()["id"]

    [imported] = import_texts(client, other_trip_id, "one")["places"]

    assert imported["outcome"] == "new"
    assert len(client.get(f"/trips/{trip_id}/places").json()) == 1


def test_borderline_reimport_joins_saved_place_when_model_says_same(
    client: TestClient, trip_id: int
) -> None:
    override(
        RoutedBackend({"first": [place("Eiffel Tower")], "second": [place("Tour Eiffel")]}, True),
        [TOWER],
    )
    [saved] = import_texts(client, trip_id, "first")["places"]

    body = import_texts(client, trip_id, "second")

    [joined] = body["places"]
    assert (joined["outcome"], joined["id"], joined["name"]) == (
        "existing",
        saved["id"],
        "Eiffel Tower",
    )
    assert (body["run"]["llm_calls"], body["run"]["tokens"]) == (2, 30)
    assert len(client.get(f"/trips/{trip_id}/places").json()) == 1


@pytest.mark.parametrize("backend_type", [RoutedBackend, AdjudicationFailsBackend])
def test_borderline_reimport_adds_a_new_place_when_model_says_different_or_fails(
    client: TestClient, trip_id: int, backend_type: type[RoutedBackend]
) -> None:
    override(
        backend_type({"first": [place("Eiffel Tower")], "second": [place("Tour Eiffel")]}),
        [TOWER],
    )
    import_texts(client, trip_id, "first")

    [added] = import_texts(client, trip_id, "second")["places"]

    assert (added["outcome"], added["name"]) == ("new", "Tour Eiffel")
    assert len(client.get(f"/trips/{trip_id}/places").json()) == 2


def test_reimport_on_another_day_flags_conflict_and_keeps_saved_day(
    client: TestClient, trip_id: int
) -> None:
    override(
        RoutedBackend({"first": [place("Eiffel Tower", 1)], "second": [place("Eiffel Tower", 3)]}),
        [TOWER],
    )
    [saved] = import_texts(client, trip_id, "first")["places"]
    assert saved["day_conflict"] is False

    [joined] = import_texts(client, trip_id, "second")["places"]

    assert (joined["id"], joined["day"], joined["day_conflict"]) == (saved["id"], 1, True)
    [stored] = client.get(f"/trips/{trip_id}/places").json()
    assert (stored["day"], stored["day_conflict"]) == (1, True)


def test_saved_place_adjudication_appears_in_the_run_trace(
    client: TestClient, trip_id: int
) -> None:
    override(
        RoutedBackend({"first": [place("Eiffel Tower")], "second": [place("Tour Eiffel")]}, True),
        [TOWER],
    )
    import_texts(client, trip_id, "first")
    run_id = import_texts(client, trip_id, "second")["run"]["id"]

    steps = client.get(f"/trips/{trip_id}/runs/{run_id}/trace").json()["steps"]

    assert [s["stage"] for s in steps] == ["extract", "geocode", "merge"]
    merge = steps[-1]
    assert merge["subject"] == "Saved place Eiffel Tower vs Tour Eiffel"
    assert merge["output"]["same"] is True


def test_run_records_how_many_places_were_new_and_matched(client: TestClient, trip_id: int) -> None:
    backend = RoutedBackend(
        {"first": [place("Eiffel Tower")], "second": [place("Eiffel Tower"), place("Louvre")]}
    )
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend, max_retries=0)
    app.dependency_overrides[get_geocoder] = lambda: NamedGeocoder(
        {"Eiffel Tower": [TOWER], "Louvre": [LOUVRE]}
    )
    import_texts(client, trip_id, "first")

    run = import_texts(client, trip_id, "second")["run"]

    assert (run["places_count"], run["new_places_count"], run["matched_places_count"]) == (2, 1, 1)
    [latest, first] = client.get(f"/trips/{trip_id}/runs").json()["items"]
    assert (latest["new_places_count"], latest["matched_places_count"]) == (1, 1)
    assert (first["new_places_count"], first["matched_places_count"]) == (1, 0)


class SamePairsBackend(RoutedBackend):
    """Says "same" only for adjudication prompts that mention one of the given names."""

    def __init__(self, extractions: dict[str, list[dict[str, Any]]], same_names: set[str]) -> None:
        super().__init__(extractions)
        self.same_names = same_names

    async def complete(self, messages: list[dict[str, str]]) -> Any:
        from app.providers.llm import Completion, Usage

        user = messages[1]["content"]
        if not user.startswith("A: "):
            return await super().complete(messages)
        same = any(name in user for name in self.same_names)
        return Completion(text=json.dumps({"same": same}), usage=Usage(model=self.model))


def test_reimporting_into_the_sample_trip_keeps_its_stops_and_budget(client: TestClient) -> None:
    for db in app.dependency_overrides[get_db]():
        seed_demo(db)
    [sample] = client.get("/trips").json()
    sample_places = client.get(f"/trips/{sample['id']}/places").json()
    itinerary = "Day 1: Tour Eiffel. Day 2: Louvre Museum, then Sainte-Chapelle."
    backend = SamePairsBackend(
        {
            itinerary: [
                place("Tour Eiffel", 1),
                place("Louvre Museum", 2),
                place("Sainte-Chapelle", 2),
            ]
        },
        same_names={"Tour Eiffel"},
    )
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend, max_retries=0)
    app.dependency_overrides[get_geocoder] = lambda: NamedGeocoder(
        {
            "Tour Eiffel": [TOWER],
            "Louvre Museum": [LOUVRE],
            "Sainte-Chapelle": [
                GeoCandidate(
                    provider_id="sc", display_name="Sainte-Chapelle", lat=48.8554, lng=2.3450
                )
            ],
        }
    )

    body = client.post(
        f"/trips/{sample['id']}/import", json={"sources": [{"label": "blog", "text": itinerary}]}
    ).json()

    outcomes = {p["name"]: p["outcome"] for p in body["places"]}
    assert outcomes == {
        "Eiffel Tower": "existing",
        "Louvre Museum": "existing",
        "Sainte-Chapelle": "new",
    }
    places = client.get(f"/trips/{sample['id']}/places").json()
    assert [p["name"] for p in places[:5]] == [p["name"] for p in sample_places]
    assert len(places) == 6
    assert len(client.get(f"/trips/{sample['id']}/bookings").json()) == 2
    assert client.get(f"/trips/{sample['id']}/expenses/summary").json()["total_home"] == 690
    run = body["run"]
    assert (run["new_places_count"], run["matched_places_count"]) == (1, 2)
    steps = client.get(f"/trips/{sample['id']}/runs/{run['id']}/trace").json()["steps"]
    assert {s["stage"] for s in steps} == {"extract", "geocode", "merge"}
    verdicts = {s["subject"]: s["output"]["same"] for s in steps if s["stage"] == "merge"}
    assert verdicts["Saved place Eiffel Tower vs Tour Eiffel"] is True
    assert verdicts["Saved place Notre-Dame Cathedral vs Sainte-Chapelle"] is False
