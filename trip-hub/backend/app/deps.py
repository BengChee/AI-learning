from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.providers.factory import build_llm, build_vision_llm
from app.providers.geocode_cache import CachedGeocoder
from app.providers.llm import LLMProvider
from app.providers.nominatim import Geocoder, NominatimGeocoder
from app.providers.ors import ORSRouter, Router
from app.providers.osrm import EstimatingRouter, FallbackRouter, OSRMRouter, StraightLineRouter
from app.providers.route_cache import CachedRouter

# One shared client so the 1 request/second limiter covers every request to the API.
_nominatim = NominatimGeocoder()


def get_router(db: Annotated[Session, Depends(get_db)]) -> Router:
    # Preferred: ORS when a key is set. Otherwise the keyless OSRM demo server (driving, with
    # walking and cycling estimated). Either way, fall back to a straight-line estimate offline.
    primary: Router
    if settings.ors_api_key:
        primary = CachedRouter(ORSRouter(settings.ors_api_key), db)
    else:
        primary = EstimatingRouter(CachedRouter(OSRMRouter(), db))
    return FallbackRouter(primary, StraightLineRouter())


def get_llm() -> LLMProvider:
    return build_llm()


def get_vision_factory() -> Callable[[bytes, str], LLMProvider]:
    return build_vision_llm


def get_geocoder(db: Annotated[Session, Depends(get_db)]) -> Geocoder:
    return CachedGeocoder(_nominatim, db)
