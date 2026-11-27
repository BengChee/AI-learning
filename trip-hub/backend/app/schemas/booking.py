from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BookingExtraction(BaseModel):
    """What the LLM reads out of one confirmation email or document."""

    type: Literal["flight", "hotel", "other"]
    provider: str | None = Field(default=None, description="Airline, hotel or company name")
    start_date: date | None = Field(default=None, description="Departure or check-in, YYYY-MM-DD")
    end_date: date | None = Field(default=None, description="Arrival or check-out, YYYY-MM-DD")
    origin: str | None = Field(default=None, description="Departure airport/city (flights)")
    destination: str | None = Field(
        default=None, description="Arrival airport/city, or the hotel's city and address"
    )
    confirmation_code: str | None = None
    cost: float | None = Field(default=None, ge=0, description="Total price as a number")
    currency: str | None = Field(default=None, description="3-letter ISO code, e.g. EUR")
    confidence: float = Field(ge=0, le=1, description="How sure this is a real booking")


class BookingIn(BaseModel):
    text: str = Field(min_length=1, max_length=50_000)


class BookingUpdate(BaseModel):
    """Manual correction: only the fields sent are changed."""

    type: Literal["flight", "hotel", "other"] | None = None
    provider: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    origin: str | None = None
    destination: str | None = None
    confirmation_code: str | None = None
    cost: float | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: Literal["flight", "hotel", "other"]
    provider: str | None
    start_date: date | None
    end_date: date | None
    origin: str | None
    destination: str | None
    confirmation_code: str | None
    cost: float | None
    currency: str | None
    confidence: float
