import math
from typing import Literal

from pydantic import BaseModel

from app.providers.nominatim import GeoCandidate, Geocoder
from app.schemas.place import PlaceCandidate

# Candidates closer than this are the same place for our purposes (e.g. one station, two nodes).
SAME_PLACE_KM = 1.0
# If a neighbouring stop is this much closer to one candidate than to all others, trust it.
NEIGHBOUR_RADIUS_KM = 30.0
# Top candidate must beat the runner-up by this importance margin to be chosen unaided.
IMPORTANCE_MARGIN = 0.15


class GeocodedPlace(BaseModel):
    place: PlaceCandidate
    status: Literal["ok", "needs_review", "not_found"]
    chosen: GeoCandidate | None = None
    candidates: list[GeoCandidate] = []
    reason: str = ""
    query: str = ""


def haversine_km(a: GeoCandidate, lat: float, lng: float) -> float:
    return distance_km(a.lat, a.lng, lat, lng)


def distance_km(lat_a: float, lng_a: float, lat_b: float, lng_b: float) -> float:
    p1, p2 = math.radians(lat_a), math.radians(lat_b)
    dphi = p2 - p1
    dlmb = math.radians(lng_b - lng_a)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _query(place: PlaceCandidate, region: str | None) -> str:
    context = (place.city, place.country) if place.city or place.country else (region,)
    return ", ".join(p for p in (place.name, *context) if p)


def _distinct(candidates: list[GeoCandidate]) -> list[GeoCandidate]:
    kept: list[GeoCandidate] = []
    for c in candidates:
        if all(haversine_km(k, c.lat, c.lng) > SAME_PLACE_KM for k in kept):
            kept.append(c)
    return kept


def _pick_by_neighbours(
    candidates: list[GeoCandidate], neighbours: list[GeoCandidate]
) -> GeoCandidate | None:
    if not neighbours:
        return None
    scored = sorted(
        (min(haversine_km(n, c.lat, c.lng) for n in neighbours), i)
        for i, c in enumerate(candidates)
    )
    nearest, runner_up = scored[0][0], scored[1][0]
    if nearest <= NEIGHBOUR_RADIUS_KM < runner_up:
        return candidates[scored[0][1]]
    return None


async def geocode_place(
    place: PlaceCandidate,
    geocoder: Geocoder,
    country_code: str | None = None,
    neighbours: list[GeoCandidate] | None = None,
    region: str | None = None,
) -> GeocodedPlace:
    """Resolve one place. Ambiguity is flagged for review, never silently resolved."""
    query = _query(place, region)
    found = await geocoder.search(query, country_code)
    resolved = _resolve(place, found, country_code, neighbours)
    return resolved.model_copy(update={"query": query})


def _resolve(
    place: PlaceCandidate,
    found: list[GeoCandidate],
    country_code: str | None,
    neighbours: list[GeoCandidate] | None,
) -> GeocodedPlace:
    if not found:
        return GeocodedPlace(place=place, status="not_found", reason="no geocoder results")

    eligible = found
    if country_code:
        eligible = [c for c in found if (c.country_code or "").lower() == country_code.lower()]
        if not eligible:
            return GeocodedPlace(
                place=place,
                status="needs_review",
                candidates=found,
                reason="no results confirmed in the requested country",
            )
    neighbour_countries = {n.country_code for n in neighbours or [] if n.country_code}
    country_matches = [
        c
        for c in eligible
        if len(neighbour_countries) == 1 and c.country_code in neighbour_countries
    ]
    if not place.city and not place.country and country_matches:
        eligible = country_matches
    if (
        neighbours
        and not place.city
        and not place.country
        and not country_matches
        and not any(
            haversine_km(n, c.lat, c.lng) <= NEIGHBOUR_RADIUS_KM
            for n in neighbours
            for c in eligible
        )
    ):
        return GeocodedPlace(
            place=place,
            status="needs_review",
            candidates=found,
            reason="results are far from resolved stops; confirm the destination",
        )

    distinct = _distinct(eligible)
    if len(distinct) == 1:
        return GeocodedPlace(place=place, status="ok", chosen=distinct[0], candidates=found)

    by_context = _pick_by_neighbours(distinct, neighbours or [])
    if by_context is not None:
        return GeocodedPlace(
            place=place,
            status="ok",
            chosen=by_context,
            candidates=found,
            reason="chosen by proximity to neighbouring stops",
        )

    ranked = sorted(distinct, key=lambda c: c.importance, reverse=True)
    if ranked[0].importance - ranked[1].importance >= IMPORTANCE_MARGIN:
        return GeocodedPlace(
            place=place,
            status="ok",
            chosen=ranked[0],
            candidates=found,
            reason="clearly most prominent candidate",
        )
    return GeocodedPlace(
        place=place,
        status="needs_review",
        candidates=ranked,
        reason=f"{len(ranked)} plausible locations",
    )
