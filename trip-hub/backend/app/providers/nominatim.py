"""Nominatim (OpenStreetMap) geocoder: one request per second, descriptive User-Agent."""

import asyncio
import time
from typing import Protocol

import httpx
from pydantic import BaseModel

USER_AGENT = "trip-hub/0.1 (learning project; github.com/BengChee/AI-learning)"


class GeocodeError(Exception):
    pass


class GeoCandidate(BaseModel):
    provider_id: str
    display_name: str
    lat: float
    lng: float
    country_code: str | None = None
    importance: float = 0.0


class Geocoder(Protocol):
    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]: ...


class NominatimGeocoder:
    def __init__(
        self,
        base_url: str = "https://nominatim.openstreetmap.org",
        client: httpx.AsyncClient | None = None,
        min_interval: float = 1.0,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/search"
        self._client = client
        self._min_interval = min_interval
        self._last_call = 0.0
        self._lock = asyncio.Lock()

    async def _throttle(self) -> None:
        # Nominatim's usage policy: max 1 request/second. The lock serialises callers.
        wait = self._last_call + self._min_interval - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_call = time.monotonic()

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        params = {"q": query, "format": "jsonv2", "limit": "5", "addressdetails": "1"}
        if country_code:
            params["countrycodes"] = country_code.lower()
        async with self._lock:
            await self._throttle()
            try:
                if self._client is not None:
                    response = await self._client.get(
                        self._url, params=params, headers={"User-Agent": USER_AGENT}
                    )
                else:
                    async with httpx.AsyncClient(timeout=30) as client:
                        response = await client.get(
                            self._url, params=params, headers={"User-Agent": USER_AGENT}
                        )
                response.raise_for_status()
                rows = response.json()
            except (httpx.HTTPError, ValueError) as err:
                raise GeocodeError(f"Nominatim request failed: {err}") from err
        try:
            return [
                GeoCandidate(
                    provider_id=f"{row['osm_type']}/{row['osm_id']}",
                    display_name=row["display_name"],
                    lat=float(row["lat"]),
                    lng=float(row["lon"]),
                    country_code=(row.get("address") or {}).get("country_code"),
                    importance=float(row.get("importance", 0.0)),
                )
                for row in rows
            ]
        except (KeyError, TypeError, ValueError) as err:
            raise GeocodeError(f"Unexpected Nominatim response: {err}") from err
