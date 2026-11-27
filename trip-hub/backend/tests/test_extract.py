import json
from pathlib import Path
from typing import Any

import pytest

from app.pipeline.extract import extract_places
from app.providers.fakes import FakeBackend
from app.providers.llm import LLMError, StructuredLLM

FIXTURES = sorted((Path(__file__).parent / "fixtures" / "extract").glob("*.json"))


def load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
async def test_extracts_expected_places(path: Path) -> None:
    case = load(path)
    backend = FakeBackend([json.dumps(case["reply"])])

    result = await extract_places(case["source"], StructuredLLM(backend))

    assert [p.name for p in result.value.places] == case["expected_names"]
    assert backend.requests[0][1]["content"] == case["source"].strip()


async def test_empty_source_skips_the_llm() -> None:
    backend = FakeBackend([])
    result = await extract_places("   \n", StructuredLLM(backend))
    assert result.value.places == []
    assert backend.requests == []


async def test_out_of_range_confidence_triggers_retry() -> None:
    bad = {"places": [{"name": "Louvre", "confidence": 1.7}]}
    good = {"places": [{"name": "Louvre", "confidence": 0.9}]}
    backend = FakeBackend([json.dumps(bad), json.dumps(good)])

    result = await extract_places("Louvre", StructuredLLM(backend))

    assert result.usage.attempts == 2
    assert result.value.places[0].confidence == 0.9


async def test_gives_clear_error_when_model_never_complies() -> None:
    llm = StructuredLLM(FakeBackend(["nope", "still nope", "no"]), max_retries=2)
    with pytest.raises(LLMError, match="No valid output"):
        await extract_places("Day 1: Louvre", llm)
