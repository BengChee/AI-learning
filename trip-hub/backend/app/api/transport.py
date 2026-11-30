import asyncio
import itertools
import logging
import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, get_db
from app.deps import get_router
from app.models.place import Place
from app.models.trip import Trip
from app.pipeline.route_recommendations import recommend_routes
from app.pipeline.transport import Leg, build_leg
from app.providers.ors import Router, RoutingError
from app.schemas.route_recommendations import RouteRecommendationRequest, RouteRecommendations

router = APIRouter(prefix="/trips/{trip_id}", tags=["transport"])
logger = logging.getLogger(__name__)
ROUTE_TIMEOUT_SECONDS = 60


def _selected_stops(
    db: Session, trip_id: int, place_ids: list[int]
) -> dict[int, tuple[float, float]]:
    if len(set(place_ids)) != len(place_ids):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Select distinct places")
    places = list(
        db.scalars(
            select(Place).where(
                Place.trip_id == trip_id,
                Place.user_id == DEFAULT_USER_ID,
                Place.id.in_(place_ids),
            )
        )
    )
    if len(places) != len(place_ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Selected place not found in this trip")
    stops: dict[int, tuple[float, float]] = {}
    for place in places:
        if (
            place.lat is None
            or place.lng is None
            or not math.isfinite(place.lat)
            or not math.isfinite(place.lng)
            or not -90 <= place.lat <= 90
            or not -180 <= place.lng <= 180
        ):
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "Every selected place needs a valid location"
            )
        stops[place.id] = (place.lat, place.lng)
    return {place_id: stops[place_id] for place_id in place_ids}


@router.post("/route-recommendations", response_model=RouteRecommendations)
async def route_recommendations(
    trip_id: int,
    payload: RouteRecommendationRequest,
    db: Annotated[Session, Depends(get_db)],
    routing: Annotated[Router, Depends(get_router)],
) -> RouteRecommendations:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    stops = _selected_stops(db, trip_id, payload.place_ids)
    try:
        async with asyncio.timeout(ROUTE_TIMEOUT_SECONDS):
            return await recommend_routes(routing, stops, payload.start_place_id)
    except TimeoutError as err:
        logger.warning("Route recommendation calculation timed out")
        raise HTTPException(
            status.HTTP_504_GATEWAY_TIMEOUT, "Route calculation timed out. Please try again."
        ) from err
    except RoutingError as err:
        logger.warning("Route recommendation provider failed")
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Could not calculate driving routes. Please try again."
        ) from err


@router.get("/legs", response_model=list[Leg])
async def list_legs(
    trip_id: int,
    db: Annotated[Session, Depends(get_db)],
    routing: Annotated[Router, Depends(get_router)],
    place_ids: Annotated[
        list[Annotated[int, Field(gt=0)]] | None, Query(min_length=2, max_length=8)
    ] = None,
) -> list[Leg]:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    if place_ids is not None:
        stops = _selected_stops(db, trip_id, place_ids)
    else:
        query = select(Place).where(
            Place.trip_id == trip_id,
            Place.user_id == DEFAULT_USER_ID,
            Place.lat.is_not(None),
            Place.lng.is_not(None),
        )
        # Without a selected route, retain the saved itinerary order.
        places = db.scalars(query.order_by(Place.day.is_(None), Place.day, Place.id))
        stops = {}
        for place in places:
            assert place.lat is not None and place.lng is not None
            stops[place.id] = (place.lat, place.lng)
    legs: list[Leg] = []
    try:
        async with asyncio.timeout(ROUTE_TIMEOUT_SECONDS if place_ids is not None else None):
            for (from_id, origin), (to_id, dest) in itertools.pairwise(stops.items()):
                legs.append(await build_leg(routing, from_id, to_id, origin, dest))
    except TimeoutError as err:
        logger.warning("Selected-route transport calculation timed out")
        raise HTTPException(
            status.HTTP_504_GATEWAY_TIMEOUT, "Transport calculation timed out. Please try again."
        ) from err
    except RoutingError as err:
        logger.warning("Transport provider failed")
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Could not load transport options. Please try again."
        ) from err
    return legs
