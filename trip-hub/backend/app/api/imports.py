from collections import Counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, get_db
from app.deps import get_geocoder, get_llm
from app.models.place import ImportRun, Place
from app.models.trip import Trip
from app.pipeline.merge import MergedPlace
from app.pipeline.orchestrate import run_pipeline
from app.providers.llm import LLMProvider
from app.providers.nominatim import GeoCandidate, Geocoder
from app.schemas.place_api import (
    ImportRequest,
    ImportResponse,
    ImportRunRead,
    PlaceRead,
    ResolveRequest,
)

router = APIRouter(prefix="/trips/{trip_id}", tags=["import"])

DbSession = Annotated[Session, Depends(get_db)]


def _get_trip(db: Session, trip_id: int) -> Trip:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    return trip


def _get_place(db: Session, trip_id: int, place_id: int) -> Place:
    place = db.get(Place, place_id)
    if place is None or place.trip_id != trip_id or place.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Place not found")
    return place


def _day_of(merged: MergedPlace) -> int | None:
    days = Counter(p.day for p in merged.provenance if p.day is not None)
    if not days:
        return None
    top = max(days.values())
    return min(d for d, n in days.items() if n == top)


def _source_ids(labels: list[str]) -> list[str]:
    ids = [label.strip() or f"Source {i + 1}" for i, label in enumerate(labels)]
    return [f"{sid} ({i + 1})" if ids.count(sid) > 1 else sid for i, sid in enumerate(ids)]


@router.post("/import", response_model=ImportResponse, status_code=status.HTTP_201_CREATED)
async def import_sources(
    trip_id: int,
    payload: ImportRequest,
    db: DbSession,
    llm: Annotated[LLMProvider, Depends(get_llm)],
    geocoder: Annotated[Geocoder, Depends(get_geocoder)],
) -> ImportResponse:
    trip = _get_trip(db, trip_id)
    ids = _source_ids([s.label for s in payload.sources])
    sources = {sid: s.text for sid, s in zip(ids, payload.sources, strict=True)}

    result = await run_pipeline(sources, llm, geocoder, region=trip.region)

    places = [
        Place(
            user_id=DEFAULT_USER_ID,
            trip_id=trip_id,
            name=m.name,
            lat=m.chosen.lat if m.chosen else None,
            lng=m.chosen.lng if m.chosen else None,
            status=m.status,
            day=_day_of(m),
            day_conflict=m.day_conflict,
            candidates=[c.model_dump() for c in m.candidates],
            provenance=[p.model_dump() for p in m.provenance],
        )
        for m in result.merged
    ]
    run = ImportRun(
        user_id=DEFAULT_USER_ID,
        trip_id=trip_id,
        model=next((u.model for u in result.usages if u.model), ""),
        sources_count=len(sources),
        places_count=len(places),
        llm_calls=sum(u.attempts for u in result.usages),
        tokens=sum(u.prompt_tokens + u.completion_tokens for u in result.usages),
        latency_ms=sum(u.latency_ms for u in result.usages),
        failed_sources=[r.source_id for r in result.sources if r.extract_failed],
    )
    db.add_all([*places, run])
    db.commit()
    return ImportResponse(
        run=ImportRunRead.model_validate(run),
        places=[PlaceRead.model_validate(p) for p in places],
    )


@router.get("/places", response_model=list[PlaceRead])
def list_places(trip_id: int, db: DbSession) -> list[Place]:
    _get_trip(db, trip_id)
    query = select(Place).where(Place.trip_id == trip_id, Place.user_id == DEFAULT_USER_ID)
    return list(db.scalars(query.order_by(Place.day.is_(None), Place.day, Place.id)))


@router.post("/places/{place_id}/resolve", response_model=PlaceRead)
def resolve_place(trip_id: int, place_id: int, payload: ResolveRequest, db: DbSession) -> Place:
    place = _get_place(db, trip_id, place_id)
    chosen = next(
        (
            GeoCandidate.model_validate(c)
            for c in place.candidates
            if c["provider_id"] == payload.provider_id
        ),
        None,
    )
    if chosen is None:
        raise HTTPException(422, "Not one of the candidates")
    place.lat, place.lng, place.status = chosen.lat, chosen.lng, "ok"
    db.commit()
    return place


@router.delete("/places/{place_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_place(trip_id: int, place_id: int, db: DbSession) -> Response:
    db.delete(_get_place(db, trip_id, place_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
