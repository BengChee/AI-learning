from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.pipeline.merge import Provenance
from app.providers.nominatim import GeoCandidate


class SourceIn(BaseModel):
    label: str = Field(default="", max_length=100)
    text: str = Field(max_length=50_000)


class ImportRequest(BaseModel):
    sources: list[SourceIn] = Field(min_length=1, max_length=10)


class PlaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    lat: float | None
    lng: float | None
    status: Literal["ok", "needs_review", "not_found"]
    day: int | None
    day_conflict: bool
    candidates: list[GeoCandidate]
    provenance: list[Provenance]


class ImportRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    model: str
    sources_count: int
    places_count: int
    llm_calls: int
    tokens: int
    latency_ms: float
    cost_usd: float | None
    failed_sources: list[str]


class RunPage(BaseModel):
    items: list[ImportRunRead]
    next_offset: int | None


class ImportResponse(BaseModel):
    run: ImportRunRead
    places: list[PlaceRead]


class ResolveRequest(BaseModel):
    provider_id: str
