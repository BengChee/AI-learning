"""Keyless routing: OSRM demo server for driving, with estimates for everything else.

The OSRM public demo server only serves the driving profile (it ignores "foot" and "bike"), so
walking and cycling are derived from the road distance at fixed speeds and marked approximate.
"""

import math

import httpx

from app.providers.nominatim import USER_AGENT
from app.providers.ors import Profile, Router, RouteResult, RoutingError

SPEED_KMH: dict[Profile, float] = {
    "driving-car": 40.0,
    "foot-walking": 5.0,
    "cycling-regular": 15.0,
}
DETOUR_FACTOR = 1.3  # straight-line distance is shorter than any real road route


class OSRMRouter:
    """Driving only. Other profiles are rejected so callers must go through EstimatingRouter."""

    def __init__(
        self,
        base_url: str = "https://router.project-osrm.org",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._client = client

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        if profile != "driving-car":
            raise RoutingError("OSRM demo server only supports driving")
        # OSRM expects lng,lat pairs separated by a semicolon.
        coords = f"{origin[1]},{origin[0]};{dest[1]},{dest[0]}"
        url = f"{self._base}/route/v1/driving/{coords}"
        params = {"overview": "false"}
        headers = {"User-Agent": USER_AGENT}
        try:
            if self._client is not None:
                response = await self._client.get(url, params=params, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as err:
            raise RoutingError(f"OSRM request failed: {err}") from err
        if data.get("code") == "NoRoute":
            return None
        try:
            route = data["routes"][0]
            return RouteResult(
                distance_m=float(route["distance"]), duration_s=float(route["duration"])
            )
        except (KeyError, IndexError, TypeError, ValueError) as err:
            raise RoutingError(f"Unexpected OSRM response: {err}") from err


class EstimatingRouter:
    """Gets the driving route from `inner`; walking and cycling reuse its distance at fixed speeds."""

    def __init__(self, inner: Router) -> None:
        self._inner = inner

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        driving = await self._inner.route("driving-car", origin, dest)
        if driving is None or profile == "driving-car":
            return driving
        hours = driving.distance_m / 1000 / SPEED_KMH[profile]
        return RouteResult(
            distance_m=driving.distance_m, duration_s=round(hours * 3600), approximate=True
        )


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


class StraightLineRouter:
    """Offline estimate: great-circle distance times a detour factor, at fixed speeds."""

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        distance = haversine_m(origin, dest) * DETOUR_FACTOR
        seconds = round(distance / 1000 / SPEED_KMH[profile] * 3600)
        return RouteResult(distance_m=round(distance), duration_s=seconds, approximate=True)


class FallbackRouter:
    """Use `primary`; if it fails, use `fallback`. Failures are not cached by callers."""

    def __init__(self, primary: Router, fallback: Router) -> None:
        self._primary = primary
        self._fallback = fallback

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        try:
            return await self._primary.route(profile, origin, dest)
        except RoutingError:
            return await self._fallback.route(profile, origin, dest)
