"""Oracle providers: answer from the gold labels. They prove the harness plumbing end to end
(scores must be 1.0) and are NOT a model baseline."""

from typing import Any, TypeVar

from pydantic import BaseModel

from app.pipeline.merge import SamePlaceVerdict, normalize
from app.providers.llm import LLMResult, Usage
from app.providers.nominatim import GeoCandidate
from app.schemas.place import ExtractionResult, PlaceCandidate

M = TypeVar("M", bound=BaseModel)


class Oracle:
    def __init__(self, case: dict[str, Any]) -> None:
        self.case = case
        self._by_name: dict[str, int] = {}
        for index, place in enumerate(case["places"]):
            for name in (place["name"], place["a"], place["b"]):
                if name:
                    self._by_name[normalize(name)] = index

    def gold_index(self, name: str) -> int | None:
        return self._by_name.get(normalize(name))


class OracleLLM(Oracle):
    async def structured(self, system: str, user: str, schema: type[M]) -> LLMResult[M]:
        usage = Usage(model="oracle", attempts=1)
        if schema is ExtractionResult:
            source_id = next(
                k for k, v in self.case["sources"].items() if v.strip() == user.strip()
            )
            places = [
                PlaceCandidate(
                    name=p["name"],
                    mention=p[source_id],
                    city=self.case["city"],
                    country=self.case["country"],
                    confidence=0.95,
                )
                for p in self.case["places"]
                if p[source_id]
            ]
            return LLMResult(
                value=schema.model_validate(ExtractionResult(places=places)), usage=usage
            )
        if schema is SamePlaceVerdict:
            first, second = (
                line.split(": ", 1)[1].split(" (city:")[0] for line in user.splitlines()
            )
            index = self.gold_index(first)
            same = index is not None and index == self.gold_index(second)
            return LLMResult(value=schema.model_validate({"same": same}), usage=usage)
        raise NotImplementedError(schema)


class OracleGeocoder(Oracle):
    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        index = self.gold_index(query.split(",")[0])
        if index is None:
            return []
        place = self.case["places"][index]
        return [
            GeoCandidate(
                provider_id=f"oracle/{index}",
                display_name=place["name"],
                lat=place["lat"],
                lng=place["lng"],
            )
        ]
