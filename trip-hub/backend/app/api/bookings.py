import logging
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.db import DEFAULT_USER_ID, get_db
from app.deps import get_llm, get_vision_factory
from app.models.booking import Booking
from app.models.trip import Trip
from app.pipeline.bookings import (
    IMAGE_TYPES,
    UnreadableDocument,
    extract_booking,
    normalize_booking_image,
    text_from_pdf,
)
from app.providers.factory import VisionNotConfigured
from app.providers.llm import LLMError, LLMProvider
from app.schemas.booking import BookingIn, BookingRead, BookingUpdate

router = APIRouter(prefix="/trips/{trip_id}/bookings", tags=["bookings"])

DbSession = Annotated[Session, Depends(get_db)]
Llm = Annotated[LLMProvider, Depends(get_llm)]
VisionFactory = Annotated[Callable[[bytes, str], LLMProvider], Depends(get_vision_factory)]
MAX_UPLOAD_BYTES = 5_000_000
MAX_TEXT_CHARS = 50_000


def _check_trip(db: Session, trip_id: int) -> None:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")


def _get_booking(db: Session, trip_id: int, booking_id: int) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None or booking.trip_id != trip_id or booking.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


async def _parse_and_save(db: Session, trip_id: int, text: str, llm: LLMProvider) -> Booking:
    try:
        result = await extract_booking(text, llm)
    except LLMError as err:
        logging.getLogger(__name__).warning("Booking parsing failed (%s)", type(err).__name__)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Could not parse booking. Check the configured model and try again.",
        ) from err
    data = result.value.model_dump()
    if data["currency"]:
        data["currency"] = data["currency"].upper()[:3]
    booking = Booking(user_id=DEFAULT_USER_ID, trip_id=trip_id, **data)
    db.add(booking)
    db.commit()
    return booking


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_from_text(trip_id: int, payload: BookingIn, db: DbSession, llm: Llm) -> Booking:
    _check_trip(db, trip_id)
    return await _parse_and_save(db, trip_id, payload.text, llm)


@router.post("/upload", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_from_upload(
    trip_id: int,
    file: UploadFile,
    db: DbSession,
    llm: Llm,
    vision_factory: VisionFactory,
) -> Booking:
    _check_trip(db, trip_id)
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File is too large")
    name = (file.filename or "").lower()
    kind = file.content_type or ""
    if kind.startswith("image/") or name.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")):
        if kind not in IMAGE_TYPES.values():
            raise HTTPException(415, "Upload a PNG, JPEG or WebP image.")
        try:
            image = await run_in_threadpool(normalize_booking_image, data, kind)
            vision = vision_factory(image, "image/png")
        except UnreadableDocument as err:
            raise HTTPException(422, str(err)) from err
        except VisionNotConfigured as err:
            raise HTTPException(503, str(err)) from err
        return await _parse_and_save(db, trip_id, "Read this booking confirmation image.", vision)
    if kind == "application/pdf" or name.endswith(".pdf"):
        try:
            text = text_from_pdf(data)
        except UnreadableDocument as err:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(err)) from err
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as err:
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Upload a text file or a PDF"
            ) from err
    if not text.strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is empty")
    return await _parse_and_save(db, trip_id, text[:MAX_TEXT_CHARS], llm)


@router.get("", response_model=list[BookingRead])
def list_bookings(trip_id: int, db: DbSession) -> list[Booking]:
    _check_trip(db, trip_id)
    query = select(Booking).where(Booking.trip_id == trip_id, Booking.user_id == DEFAULT_USER_ID)
    # Timeline order: dated bookings first by start date, undated last.
    return list(
        db.scalars(query.order_by(Booking.start_date.is_(None), Booking.start_date, Booking.id))
    )


@router.patch("/{booking_id}", response_model=BookingRead)
def update_booking(trip_id: int, booking_id: int, payload: BookingUpdate, db: DbSession) -> Booking:
    booking = _get_booking(db, trip_id, booking_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "type" and value is None:
            continue
        setattr(booking, field, value.upper() if field == "currency" and value else value)
    # A manual edit means a human has checked it.
    booking.confidence = 1.0
    db.commit()
    return booking


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(trip_id: int, booking_id: int, db: DbSession) -> Response:
    db.delete(_get_booking(db, trip_id, booking_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
