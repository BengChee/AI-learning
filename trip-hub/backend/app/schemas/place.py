from pydantic import BaseModel, Field


class PlaceCandidate(BaseModel):
    """A place mentioned in one itinerary source, before geocoding or merging."""

    name: str = Field(min_length=1, description="Place name as best understood, typos fixed")
    mention: str = Field(default="", description="Short verbatim snippet from the source")
    city: str | None = None
    country: str | None = None
    day: int | None = Field(default=None, ge=1, description="Trip day number if stated")
    notes: str | None = None
    confidence: float = Field(ge=0, le=1, description="How sure this is a real, visitable place")


class ExtractionResult(BaseModel):
    places: list[PlaceCandidate]
