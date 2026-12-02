from collections import Counter
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, get_db
from app.deps import get_geocoder, get_llm
from app.models.place import ImportRun, Place, RunTraceStep
from app.models.trip import Trip
from app.pipeline.geocode import GeocodedPlace
from app.pipeline.merge import (
    Adjudication,
    MergedPlace,
    PlaceDescription,
    adjudicate,
    classify_pair,
)
from app.pipeline.orchestrate import PipelineResult, SourceRun, run_pipeline
from app.providers.llm import LLMProvider, Usage
from app.providers.nominatim import GeoCandidate, Geocoder
from app.schemas.place_api import (
    ImportedPlaceRead,
    ImportOutcome,
    ImportRequest,
    ImportResponse,
    ImportRunRead,
    PlaceRead,
    ResolveRequest,
    RunPage,
    RunTraceRead,
    TraceStepRead,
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


def _cost_estimate(result: PipelineResult, usages: list[Usage]) -> float | None:
    if any(r.extract_failed for r in result.sources):
        return None  # Failed calls may have consumed tokens that were not reported.
    uncached = [u for u in usages if not u.cached]
    if not uncached:
        return 0.0
    input_rate, output_rate = (
        settings.llm_input_usd_per_million,
        settings.llm_output_usd_per_million,
    )
    if input_rate is None or output_rate is None:
        return None
    return (
        sum(u.prompt_tokens * input_rate + u.completion_tokens * output_rate for u in uncached)
        / 1_000_000
    )


def _merged_description(merged: MergedPlace) -> PlaceDescription:
    chosen = merged.chosen
    return PlaceDescription(
        name=merged.name, lat=chosen.lat if chosen else None, lng=chosen.lng if chosen else None
    )


def _saved_description(saved: Place) -> PlaceDescription:
    return PlaceDescription(name=saved.name, lat=saved.lat, lng=saved.lng)


@dataclass(frozen=True)
class SavedMatch:
    place: Place | None
    adjudication: Adjudication | None = None


async def _find_saved_match(
    merged: MergedPlace, saved_places: list[Place], llm: LLMProvider
) -> SavedMatch:
    """A clear match joins; the first borderline pair is put to the model; otherwise no match."""
    description = _merged_description(merged)
    decisions = [
        (saved, classify_pair(_saved_description(saved), description)) for saved in saved_places
    ]
    clear = next((saved for saved, decision in decisions if decision == "same"), None)
    if clear is not None:
        return SavedMatch(place=clear)
    borderline = next((saved for saved, decision in decisions if decision == "ask"), None)
    if borderline is None:
        return SavedMatch(place=None)
    saved_description = _saved_description(borderline)
    check = await adjudicate(saved_description, description, llm)
    return SavedMatch(
        place=borderline if check.same else None,
        adjudication=Adjudication(a=saved_description, b=description, check=check),
    )


def _new_place(trip_id: int, merged: MergedPlace) -> Place:
    return Place(
        user_id=DEFAULT_USER_ID,
        trip_id=trip_id,
        name=merged.name,
        lat=merged.chosen.lat if merged.chosen else None,
        lng=merged.chosen.lng if merged.chosen else None,
        status=merged.status,
        day=_day_of(merged),
        day_conflict=merged.day_conflict,
        candidates=[c.model_dump() for c in merged.candidates],
        provenance=[p.model_dump() for p in merged.provenance],
    )


def _join_saved_place(saved: Place, merged: MergedPlace) -> None:
    """The saved place wins: new mentions join its provenance; a different day is flagged."""
    saved.provenance = [*saved.provenance, *(p.model_dump() for p in merged.provenance)]
    new_days = {p.day for p in merged.provenance if p.day is not None}
    if saved.day is not None and new_days - {saved.day}:
        saved.day_conflict = True


def _imported_read(place: Place, outcome: ImportOutcome) -> ImportedPlaceRead:
    return ImportedPlaceRead(**PlaceRead.model_validate(place).model_dump(), outcome=outcome)


def _extract_step(run_id: int, position: int, source: SourceRun) -> RunTraceStep:
    trace = source.extract_trace
    return RunTraceStep(
        run_id=run_id,
        position=position,
        stage="extract",
        subject=source.source_id,
        status="failed" if source.extract_failed else "ok",
        error=source.extract_error,
        prompt=trace.prompt if trace else [],
        attempts=[a.model_dump() for a in trace.attempts] if trace else [],
        output=source.extraction.model_dump() if source.extraction else None,
        usage=None if source.extract_failed else source.extract_usage.model_dump(),
    )


def _geocode_step(
    run_id: int, position: int, source_id: str, geocoded: GeocodedPlace
) -> RunTraceStep:
    return RunTraceStep(
        run_id=run_id,
        position=position,
        stage="geocode",
        subject=f"{source_id}: {geocoded.place.name}",
        status="ok",
        output={
            "query": geocoded.query,
            "outcome": geocoded.status,
            "reason": geocoded.reason,
            "chosen": geocoded.chosen.model_dump() if geocoded.chosen else None,
            "candidates": [c.model_dump() for c in geocoded.candidates],
        },
    )


SAVED_PLACE_SUBJECT_PREFIX = "Saved place "


def _merge_step(
    run_id: int, position: int, adjudication: Adjudication, subject_prefix: str = ""
) -> RunTraceStep:
    check, trace = adjudication.check, adjudication.check.trace
    failed = check.error is not None
    return RunTraceStep(
        run_id=run_id,
        position=position,
        stage="merge",
        subject=f"{subject_prefix}{adjudication.a.name} vs {adjudication.b.name}",
        status="failed" if failed else "ok",
        error=check.error,
        prompt=trace.prompt if trace else [],
        attempts=[a.model_dump() for a in trace.attempts] if trace else [],
        output=None if failed else {"same": check.same, "reason": check.reason},
        usage=check.usage.model_dump() if check.usage else None,
    )


def _trace_steps(
    run_id: int, result: PipelineResult, saved_adjudications: list[Adjudication]
) -> list[RunTraceStep]:
    """Pipeline order: per source extract then geocode; merge steps; saved-place questions."""
    steps: list[RunTraceStep] = []
    for source in result.sources:
        steps.append(_extract_step(run_id, len(steps), source))
        for geocoded in source.geocoded:
            steps.append(_geocode_step(run_id, len(steps), source.source_id, geocoded))
    for adjudication in result.adjudications:
        steps.append(_merge_step(run_id, len(steps), adjudication))
    for adjudication in saved_adjudications:
        steps.append(_merge_step(run_id, len(steps), adjudication, SAVED_PLACE_SUBJECT_PREFIX))
    return steps


def _get_run(db: Session, trip_id: int, run_id: int) -> ImportRun:
    _get_trip(db, trip_id)
    run = db.get(ImportRun, run_id)
    if run is None or run.trip_id != trip_id or run.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found")
    return run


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

    saved_places = list(
        db.scalars(select(Place).where(Place.trip_id == trip_id, Place.user_id == DEFAULT_USER_ID))
    )
    imported: list[tuple[Place, ImportOutcome]] = []
    saved_adjudications: list[Adjudication] = []
    for merged in result.merged:
        match = await _find_saved_match(merged, saved_places, llm)
        if match.adjudication is not None:
            saved_adjudications.append(match.adjudication)
        if match.place is None:
            imported.append((_new_place(trip_id, merged), "new"))
        else:
            _join_saved_place(match.place, merged)
            imported.append((match.place, "existing"))
    places = [place for place, outcome in imported if outcome == "new"]
    usages = [*result.usages, *(a.check.usage for a in saved_adjudications if a.check.usage)]
    run = ImportRun(
        user_id=DEFAULT_USER_ID,
        trip_id=trip_id,
        model=next((u.model for u in usages if u.model), ""),
        sources_count=len(sources),
        places_count=len(imported),
        new_places_count=len(places),
        matched_places_count=len(imported) - len(places),
        llm_calls=sum(u.attempts for u in usages),
        tokens=sum(u.prompt_tokens + u.completion_tokens for u in usages),
        latency_ms=sum(u.latency_ms for u in usages),
        cost_usd=_cost_estimate(result, usages),
        failed_sources=[r.source_id for r in result.sources if r.extract_failed],
        trace_status="captured" if settings.store_run_traces else "disabled",
    )
    db.add_all([*places, run])
    db.flush()
    if settings.store_run_traces:
        db.add_all(_trace_steps(run.id, result, saved_adjudications))
    db.commit()
    return ImportResponse(
        run=ImportRunRead.model_validate(run),
        places=[_imported_read(place, outcome) for place, outcome in imported],
    )


@router.get("/runs", response_model=RunPage)
def list_runs(
    trip_id: int,
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RunPage:
    _get_trip(db, trip_id)
    rows = list(
        db.scalars(
            select(ImportRun)
            .where(ImportRun.trip_id == trip_id, ImportRun.user_id == DEFAULT_USER_ID)
            .order_by(ImportRun.id.desc())
            .offset(offset)
            .limit(limit + 1)
        )
    )
    return RunPage(
        items=[ImportRunRead.model_validate(row) for row in rows[:limit]],
        next_offset=offset + limit if len(rows) > limit else None,
    )


@router.get("/runs/{run_id}/trace", response_model=RunTraceRead)
def get_run_trace(trip_id: int, run_id: int, db: DbSession) -> RunTraceRead:
    run = _get_run(db, trip_id, run_id)
    steps = db.scalars(
        select(RunTraceStep).where(RunTraceStep.run_id == run.id).order_by(RunTraceStep.position)
    )
    return RunTraceRead.model_validate(
        {
            "run_id": run.id,
            "trace_status": run.trace_status,
            "steps": [TraceStepRead.model_validate(step) for step in steps],
        }
    )


@router.delete("/runs/{run_id}/trace", status_code=status.HTTP_204_NO_CONTENT)
def delete_run_trace(trip_id: int, run_id: int, db: DbSession) -> Response:
    """Remove a run's stored prompts and replies; the run's metadata is kept."""
    run = _get_run(db, trip_id, run_id)
    db.execute(delete(RunTraceStep).where(RunTraceStep.run_id == run.id))
    if run.trace_status == "captured":
        run.trace_status = "deleted"
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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


from app.config import settings
