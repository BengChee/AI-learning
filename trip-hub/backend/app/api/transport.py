import itertools
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, get_db
from app.deps import get_router
from app.models.place import Place
from app.models.trip import Trip
from app.pipeline.transport import Leg, build_leg
from app.providers.ors import Router, RoutingError

router = APIRouter(prefix="/trips/{trip_id}", tags=["transport"])


@router.get("/legs", response_model=list[Leg])
async def list_legs(
    trip_id: int,
    db: Annotated[Session, Depends(get_db)],
    routing: Annotated[Router, Depends(get_router)],
) -> list[Leg]:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    query = select(Place).where(
        Place.trip_id == trip_id,
        Place.user_id == DEFAULT_USER_ID,
        Place.lat.is_not(None),
        Place.lng.is_not(None),
    )
    # Same order as the places list, so legs follow the itinerary.
    places = list(db.scalars(query.order_by(Place.day.is_(None), Place.day, Place.id)))
    legs: list[Leg] = []
    try:
        for a, b in itertools.pairwise(places):
            assert a.lat is not None and a.lng is not None
            assert b.lat is not None and b.lng is not None
            legs.append(await build_leg(routing, a.id, b.id, (a.lat, a.lng), (b.lat, b.lng)))
    except RoutingError as err:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(err)) from err
    return legs
