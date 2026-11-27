import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import geocode_cache  # noqa: F401
from app.pipeline.geocode import geocode_place
from app.providers.geocode_cache import CachedGeocoder
from app.providers.nominatim import USER_AGENT, GeoCandidate, GeocodeError, NominatimGeocoder
from app.schemas.place import PlaceCandidate

ROWS = json.loads(
    (Path(__file__).parent / "fixtures" / "geocode" / "central_station.json").read_text("utf-8")
)["rows"]


def place(name: str, **kw: str) -> PlaceCandidate:
    return PlaceCandidate(name=name, confidence=0.9, **kw)  # type: ignore[arg-type]


def cand(pid: str, lat: float, lng: float, importance: float = 0.5) -> GeoCandidate:
    return GeoCandidate(provider_id=pid, display_name=pid, lat=lat, lng=lng, importance=importance)


class FakeGeocoder:
    def __init__(self, results: list[GeoCandidate]) -> None:
        self.results = results
        self.calls: list[tuple[str, str | None]] = []

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        self.calls.append((query, country_code))
        return self.results


def nominatim(handler: httpx.MockTransport, interval: float = 0) -> NominatimGeocoder:
    return NominatimGeocoder(client=httpx.AsyncClient(transport=handler), min_interval=interval)


async def test_nominatim_parses_rows_and_sends_user_agent() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=ROWS)

    results = await nominatim(httpx.MockTransport(handler)).search("Central Station", "au")
    assert [r.provider_id for r in results] == ["node/1", "node/2"]
    assert results[0].lat == pytest.approx(-33.8832)
    assert seen[0].headers["User-Agent"] == USER_AGENT
    assert seen[0].url.params["countrycodes"] == "au"


async def test_nominatim_http_error_raises() -> None:
    geocoder = nominatim(httpx.MockTransport(lambda r: httpx.Response(503)))
    with pytest.raises(GeocodeError):
        await geocoder.search("x")


async def test_nominatim_rate_limits_requests() -> None:
    import time

    geocoder = nominatim(httpx.MockTransport(lambda r: httpx.Response(200, json=[])), 0.2)
    start = time.monotonic()
    for _ in range(3):
        await geocoder.search("x")
    assert time.monotonic() - start >= 0.4


async def test_cache_hit_skips_inner_geocoder() -> None:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    inner = FakeGeocoder([cand("a", 35.0, 139.0)])
    with Session(engine) as db:
        cached = CachedGeocoder(inner, db)
        first = await cached.search("Tokyo  Tower")
        second = await cached.search("tokyo tower")
    assert first == second
    assert len(inner.calls) == 1
    assert (cached.hits, cached.misses) == (1, 1)


async def test_single_result_is_ok() -> None:
    result = await geocode_place(place("Senso-ji"), FakeGeocoder([cand("a", 35.71, 139.79)]))
    assert result.status == "ok" and result.chosen is not None


async def test_no_results_is_not_found() -> None:
    assert (await geocode_place(place("Nowhere"), FakeGeocoder([]))).status == "not_found"


async def test_near_duplicate_candidates_are_not_ambiguous() -> None:
    twins = [cand("a", 35.6812, 139.7671), cand("b", 35.6813, 139.7672)]
    assert (await geocode_place(place("Tokyo Station"), FakeGeocoder(twins))).status == "ok"


async def test_central_station_is_flagged_for_review() -> None:
    rows = [
        GeoCandidate(
            provider_id=r["display_name"],
            display_name=r["display_name"],
            lat=float(r["lat"]),
            lng=float(r["lon"]),
            importance=r["importance"],
        )
        for r in ROWS
    ]
    result = await geocode_place(place("Central Station"), FakeGeocoder(rows))
    assert result.status == "needs_review"
    assert result.chosen is None
    assert len(result.candidates) == 2


async def test_neighbouring_stops_disambiguate() -> None:
    sydney, amsterdam = cand("syd", -33.8832, 151.2064), cand("ams", 52.3791, 4.9003)
    neighbour = cand("opera-house", -33.8568, 151.2153)
    result = await geocode_place(
        place("Central Station"), FakeGeocoder([amsterdam, sydney]), neighbours=[neighbour]
    )
    assert result.status == "ok"
    assert result.chosen is not None and result.chosen.provider_id == "syd"


async def test_clearly_prominent_candidate_wins() -> None:
    big, small = cand("big", 48.85, 2.35, 0.9), cand("small", 33.0, -97.0, 0.3)
    result = await geocode_place(place("Paris"), FakeGeocoder([small, big]))
    assert result.status == "ok"
    assert result.chosen is not None and result.chosen.provider_id == "big"


async def test_query_includes_city_and_country_hint_is_passed() -> None:
    geocoder = FakeGeocoder([cand("a", 1.0, 1.0)])
    await geocode_place(place("Senso-ji", city="Tokyo", country="Japan"), geocoder, "jp")
    assert geocoder.calls == [("Senso-ji, Tokyo, Japan", "jp")]
