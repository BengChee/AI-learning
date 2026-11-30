from typing import Annotated, Self

from pydantic import BaseModel, Field, model_validator

PlaceId = Annotated[int, Field(strict=True, gt=0)]


class RouteRecommendationRequest(BaseModel):
    place_ids: list[PlaceId] = Field(min_length=2, max_length=8)
    start_place_id: PlaceId

    @model_validator(mode="after")
    def check_selection(self) -> Self:
        if len(set(self.place_ids)) != len(self.place_ids):
            raise ValueError("Select distinct places")
        if self.start_place_id not in self.place_ids:
            raise ValueError("Starting place must be selected")
        return self


class RouteRecommendation(BaseModel):
    place_ids: list[int]
    duration_s: float
    distance_m: float
    approximate: bool


class RouteRecommendations(BaseModel):
    orders_evaluated: int
    feasible_orders: int
    approximate: bool
    routes: list[RouteRecommendation]
