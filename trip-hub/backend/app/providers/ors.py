"""OpenRouteService directions client (driving, walking, cycling)."""

from typing import Literal, Protocol

import httpx
from pydantic import BaseModel, Field

Profile = Literal["driving-car", "foot-walking", "cycling-regular"]
PROFILES: tuple[Profile, ...] = ("driving-car", "foot-walking", "cycling-regular")


class RoutingError(Exception):
    pass


class RouteResult(BaseModel):
    distance_m: float = Field(ge=0, allow_inf_nan=False)
    duration_s: float = Field(ge=0, allow_inf_nan=False)
    approximate: bool = False


class Router(Protocol):
    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        """Points are (lat, lng). Returns None when no route exists (e.g. across an ocean)."""
        ...


class ORSRouter:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openrouteservice.org",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._key = api_key
        self._base = base_url.rstrip("/")
        self._client = client

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        url = f"{self._base}/v2/directions/{profile}"
        # ORS expects [lng, lat] order.
        body = {"coordinates": [[origin[1], origin[0]], [dest[1], dest[0]]]}
        headers = {"Authorization": self._key}
        try:
            if self._client is not None:
                response = await self._client.post(url, json=body, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.post(url, json=body, headers=headers)
            if response.status_code == 404:
                return None
            if response.status_code == 400 and "routable point" in response.text.lower():
                return None
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as err:
            raise RoutingError(f"OpenRouteService request failed: {err}") from err
        try:
            summary = data["routes"][0]["summary"]
            return RouteResult(
                distance_m=float(summary["distance"]), duration_s=float(summary["duration"])
            )
        except (KeyError, IndexError, TypeError, ValueError) as err:
            raise RoutingError(f"Unexpected OpenRouteService response: {err}") from err
