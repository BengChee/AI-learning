import json

from app.pipeline.geocode import GeocodedPlace
from app.pipeline.merge import SourcedPlace, merge_places, name_similarity
from app.providers.fakes import FakeBackend
from app.providers.llm import StructuredLLM
from app.providers.nominatim import GeoCandidate
from app.schemas.place import PlaceCandidate


def item(
    source: str,
    name: str,
    coords: tuple[float, float] | None,
    day: int | None = None,
    city: str | None = None,
    confidence: float = 0.9,
) -> SourcedPlace:
    chosen = (
        GeoCandidate(provider_id=name, display_name=name, lat=coords[0], lng=coords[1])
        if coords
        else None
    )
    place = PlaceCandidate(name=name, day=day, city=city, confidence=confidence, mention=name)
    return SourcedPlace(
        source_id=source,
        geocoded=GeocodedPlace(place=place, status="ok" if chosen else "not_found", chosen=chosen),
    )


def llm(*verdicts: bool) -> tuple[StructuredLLM, FakeBackend]:
    backend = FakeBackend([json.dumps({"same": v, "reason": "test"}) for v in verdicts])
    return StructuredLLM(backend), backend


TOWER = (48.8584, 2.2945)


async def test_exact_duplicates_merge_with_provenance() -> None:
    model, backend = llm()
    result = await merge_places(
        [item("blog", "Eiffel Tower", TOWER, 1), item("friend", "Eiffel Tower", TOWER, 1)], model
    )
    assert len(result.places) == 1
    assert [p.source_id for p in result.places[0].provenance] == ["blog", "friend"]
    assert backend.requests == []


async def test_typo_variant_close_by_merges_without_llm() -> None:
    model, backend = llm()
    result = await merge_places(
        [
            item("a", "Senso-ji Temple", (35.7148, 139.7967)),
            item("b", "Sensoji Temple", (35.7149, 139.7968)),
        ],
        model,
    )
    assert len(result.places) == 1 and backend.requests == []


async def test_translation_at_same_spot_goes_to_llm() -> None:
    model, backend = llm(True)
    result = await merge_places(
        [item("a", "Eiffel Tower", TOWER), item("b", "Tour Eiffel", (48.8583, 2.2944))], model
    )
    assert len(result.places) == 1
    assert len(backend.requests) == 1 and result.llm_calls == 1


async def test_llm_can_keep_close_places_separate() -> None:
    model, _ = llm(False)
    result = await merge_places(
        [item("a", "Ginza Mall", (35.67, 139.76)), item("b", "Sushi Dai", (35.6701, 139.7601))],
        model,
    )
    assert len(result.places) == 2


async def test_same_name_far_apart_stays_separate() -> None:
    model, backend = llm()
    result = await merge_places(
        [
            item("a", "Central Station", (-33.88, 151.21)),
            item("b", "Central Station", (52.38, 4.90)),
        ],
        model,
    )
    assert len(result.places) == 2 and backend.requests == []


async def test_day_conflict_is_flagged() -> None:
    model, _ = llm()
    result = await merge_places(
        [item("a", "Louvre", (48.86, 2.3376), 1), item("b", "Louvre", (48.86, 2.3376), 3)], model
    )
    assert result.places[0].day_conflict is True


async def test_same_source_entries_are_never_merged() -> None:
    model, _ = llm()
    result = await merge_places(
        [item("a", "Louvre", (48.86, 2.3376), 1), item("a", "Louvre", (48.86, 2.3376), 4)], model
    )
    assert len(result.places) == 2


async def test_ungeocoded_places_merge_by_name_and_city() -> None:
    model, _ = llm()
    result = await merge_places(
        [
            item("a", "Hidden Cafe", None, city="Kyoto"),
            item("b", "Hidden Cafe", None, city="Kyoto"),
        ],
        model,
    )
    assert len(result.places) == 1
    assert result.places[0].status == "not_found"


async def test_ungeocoded_different_cities_stay_separate() -> None:
    model, backend = llm()
    result = await merge_places(
        [
            item("a", "Hidden Cafe", None, city="Kyoto"),
            item("b", "Hidden Cafe", None, city="Osaka"),
        ],
        model,
    )
    assert len(result.places) == 2 and backend.requests == []


async def test_merged_place_prefers_geocoded_member_and_best_name() -> None:
    model, _ = llm()
    result = await merge_places(
        [
            item("a", "Eiffel Tower", None, confidence=0.6),
            item("b", "Eiffel Tower", TOWER, confidence=0.9),
        ],
        model,
    )
    merged = result.places[0]
    assert merged.status == "ok" and merged.chosen is not None


def test_name_similarity_ignores_case_accents_punctuation() -> None:
    assert name_similarity("Café Tortoni!", "cafe tortoni") == 1.0
