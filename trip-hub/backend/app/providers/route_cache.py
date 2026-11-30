import json

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.route_cache import RouteCache
from app.providers.ors import Profile, Router, RouteResult


class CachedRouter:
    """DB cache in front of any router. 'No route' results are cached too."""

    def __init__(self, inner: Router, db: Session) -> None:
        self._inner = inner
        self._db = db
        self.hits = 0
        self.misses = 0

    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        # 5 decimals is about 1 m, so near-identical coordinates share a cache entry.
        key = f"{profile}|{origin[0]:.5f},{origin[1]:.5f}|{dest[0]:.5f},{dest[1]:.5f}"
        row = self._db.scalar(select(RouteCache).where(RouteCache.cache_key == key))
        if row is not None:
            self.hits += 1
            data = json.loads(row.result_json)
            return RouteResult.model_validate(data) if data else None
        self.misses += 1
        result = await self._inner.route(profile, origin, dest)
        self._db.add(
            RouteCache(
                cache_key=key, result_json=json.dumps(result.model_dump() if result else None)
            )
        )
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            # Another request may have cached this edge while we awaited the provider.
            row = self._db.scalar(select(RouteCache).where(RouteCache.cache_key == key))
            if row is None:
                raise
            data = json.loads(row.result_json)
            return RouteResult.model_validate(data) if data else None
        return result
