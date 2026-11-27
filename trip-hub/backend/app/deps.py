from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.providers.factory import build_llm
from app.providers.geocode_cache import CachedGeocoder
from app.providers.llm import LLMProvider
from app.providers.nominatim import Geocoder, NominatimGeocoder

# One shared client so the 1 request/second limiter covers every request to the API.
_nominatim = NominatimGeocoder()


def get_llm() -> LLMProvider:
    return build_llm()


def get_geocoder(db: Annotated[Session, Depends(get_db)]) -> Geocoder:
    return CachedGeocoder(_nominatim, db)
