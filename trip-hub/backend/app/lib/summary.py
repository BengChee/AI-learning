from collections import defaultdict

from app.lib.fx import UnknownCurrency, convert
from app.schemas.expense import Summary, SummaryItem

BOOKING_CATEGORY = {"flight": "transport", "hotel": "lodging", "other": "other"}


def summarize(
    items: list[SummaryItem], home_currency: str, rates: dict[str, float] | None = None
) -> Summary:
    by_category: dict[str, float] = defaultdict(float)
    by_day: dict[str, float] = defaultdict(float)
    by_currency: dict[str, float] = defaultdict(float)
    converted: list[SummaryItem] = []
    unconverted: list[SummaryItem] = []
    for item in items:
        by_currency[item.currency] += item.amount
        try:
            home = convert(item.amount, item.currency, home_currency, rates)
        except UnknownCurrency:
            unconverted.append(item)
            continue
        item = item.model_copy(update={"home_amount": round(home, 2)})
        converted.append(item)
        by_category[item.category] += home
        by_day[item.date.isoformat() if item.date else "undated"] += home
    total = sum(by_category.values())
    return Summary(
        home_currency=home_currency,
        items=converted + unconverted,
        total_home=round(total, 2),
        by_category={k: round(v, 2) for k, v in sorted(by_category.items())},
        by_day={k: round(v, 2) for k, v in sorted(by_day.items())},
        by_currency={k: round(v, 2) for k, v in sorted(by_currency.items())},
        unconverted=unconverted,
    )
