import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["transport", "lodging", "food", "activities", "shopping", "other"]


class ExpenseIn(BaseModel):
    description: str = Field(min_length=1, max_length=300)
    category: Category = "other"
    amount: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    date: dt.date | None = None


class ExpenseRead(ExpenseIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


class SummaryItem(BaseModel):
    description: str
    category: Category
    amount: float
    currency: str
    date: dt.date | None
    source: Literal["expense", "booking"]
    source_id: int
    home_amount: float | None  # None when the currency has no rate


class Summary(BaseModel):
    home_currency: str
    items: list[SummaryItem]
    total_home: float
    by_category: dict[str, float]
    by_day: dict[str, float]  # ISO date, or "undated"; home currency
    by_currency: dict[str, float]  # original currency, unconverted
    unconverted: list[SummaryItem]
