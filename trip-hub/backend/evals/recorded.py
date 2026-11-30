"""Replay captured provider responses. Missing recordings fail closed; never call a service."""

import json
from pathlib import Path

from app.providers.geocode_cache import geocode_key
from app.providers.llm import CachingBackend, Completion, Messages, StructuredLLM
from app.providers.nominatim import GeoCandidate

RECORDED_MODEL = "qwen2.5:7b-instruct"


class MissingRecordingError(RuntimeError):
    pass


class NoNetworkBackend:
    def __init__(self, model: str) -> None:
        self.model = model

    async def complete(self, messages: Messages) -> Completion:
        raise MissingRecordingError(
            "Missing LLM recording; offline evaluation cannot call a model."
        )


def recorded_llm(root: Path, model: str = RECORDED_MODEL) -> StructuredLLM:
    return StructuredLLM(CachingBackend(NoNetworkBackend(model), root / "llm"))


class RecordedGeocoder:
    def __init__(self, path: Path) -> None:
        self._rows: dict[str, list[dict[str, object]]] = json.loads(path.read_text("utf-8"))

    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        key = geocode_key(query, country_code)
        if key not in self._rows:
            raise MissingRecordingError(f"Missing geocoder recording: {key}")
        return [GeoCandidate.model_validate(row) for row in self._rows[key]]
