import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.geocode_cache import GeocodeCache
from app.providers.nominatim import GeoCandidate, Geocoder


def geocode_key(query: str, country_code: str | None = None) -> str:
    return f"{(country_code or '').lower()}|{' '.join(query.lower().split())}"


class CachedGeocoder:
    """DB cache in front of any geocoder. Empty results are cached too (no repeat misses)."""

    def __init__(self, inner: Geocoder, db: Session) -> None:
        self._inner = inner
        self._db = db
        self.hits = 0
        self.misses = 0

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        key = geocode_key(query, country_code)
        row = self._db.scalar(select(GeocodeCache).where(GeocodeCache.cache_key == key))
        if row is not None:
            self.hits += 1
            return [GeoCandidate.model_validate(c) for c in json.loads(row.results_json)]
        self.misses += 1
        results = await self._inner.search(query, country_code)
        payload = json.dumps([c.model_dump() for c in results])
        self._db.add(GeocodeCache(cache_key=key, results_json=payload))
        self._db.commit()
        return results
