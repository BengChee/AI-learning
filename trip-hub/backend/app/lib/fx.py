"""Currency conversion from a static rates file (no live FX calls)."""

import json
from functools import lru_cache
from pathlib import Path

RATES_PATH = Path(__file__).resolve().parent.parent / "data" / "fx_rates.json"


class UnknownCurrency(Exception):
    pass


@lru_cache
def load_rates(path: Path = RATES_PATH) -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {code.upper(): float(rate) for code, rate in data["per_usd"].items()}


def convert(
    amount: float, from_currency: str, to_currency: str, rates: dict[str, float] | None = None
) -> float:
    table = rates if rates is not None else load_rates()
    src, dst = from_currency.upper(), to_currency.upper()
    for code in (src, dst):
        if code not in table:
            raise UnknownCurrency(code)
    # Go through USD: amount / (src per USD) gives USD, then multiply by (dst per USD).
    return amount / table[src] * table[dst]
