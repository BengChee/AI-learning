from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.providers.factory import build_llm
from app.providers.geocode_cache import CachedGeocoder
from app.providers.llm import LLMProvider
from app.providers.nominatim import Geocoder, NominatimGeocoder
from app.providers.ors import ORSRouter, Profile, Router, RouteResult, RoutingError
from app.providers.route_cache import CachedRouter

# One shared client so the 1 request/second limiter covers every request to the API.
_nominatim = NominatimGeocoder()


class _MissingKeyRouter:
    async def route(
        self, profile: Profile, origin: tuple[float, float], dest: tuple[float, float]
    ) -> RouteResult | None:
        raise RoutingError("ORS_API_KEY is not set")


def get_router(db: Annotated[Session, Depends(get_db)]) -> Router:
    inner: Router = ORSRouter(settings.ors_api_key) if settings.ors_api_key else _MissingKeyRouter()
    return CachedRouter(inner, db)


def get_llm() -> LLMProvider:
    return build_llm()


def get_geocoder(db: Annotated[Session, Depends(get_db)]) -> Geocoder:
    return CachedGeocoder(_nominatim, db)
