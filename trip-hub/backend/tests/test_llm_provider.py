import json
from pathlib import Path

import httpx
import pytest
from pydantic import BaseModel

from app.config import Settings
from app.providers.factory import build_llm, build_vision_llm
from app.providers.fakes import FakeBackend
from app.providers.llm import CachingBackend, LLMError, StructuredLLM, extract_json
from app.providers.openai_compat import OpenAICompatBackend


class Place(BaseModel):
    name: str
    day: int


class Places(BaseModel):
    places: list[Place]


GOOD = '{"places": [{"name": "Senso-ji", "day": 1}]}'


async def test_returns_validated_object_and_usage() -> None:
    llm = StructuredLLM(FakeBackend([GOOD]))
    result = await llm.structured("Extract places.", "Day 1: Senso-ji", Places)
    assert result.value.places[0].name == "Senso-ji"
    assert result.usage.attempts == 1
    assert result.usage.prompt_tokens == 10


async def test_schema_is_sent_to_the_model() -> None:
    backend = FakeBackend([GOOD])
    await StructuredLLM(backend).structured("Extract places.", "text", Places)
    system = backend.requests[0][0]["content"]
    assert "JSON Schema" in system and '"places"' in system


async def test_retries_with_validation_error_then_succeeds() -> None:
    backend = FakeBackend(['{"places": [{"name": "X"}]}', GOOD])
    result = await StructuredLLM(backend).structured("s", "u", Places)
    assert result.usage.attempts == 2
    assert result.usage.prompt_tokens == 20  # usage is summed across attempts
    feedback = backend.requests[1][-1]["content"]
    assert "invalid" in feedback and "day" in feedback


async def test_raises_after_max_retries() -> None:
    llm = StructuredLLM(FakeBackend(["not json"] * 3), max_retries=2)
    with pytest.raises(LLMError, match="3 attempts"):
        await llm.structured("s", "u", Places)


def test_extract_json_handles_code_fences_and_prose() -> None:
    assert json.loads(extract_json('Sure!\n```json\n{"a": 1}\n```')) == {"a": 1}
    assert json.loads(extract_json('Here: {"a": 1} done')) == {"a": 1}


async def test_cache_replays_identical_requests(tmp_path: Path) -> None:
    inner = FakeBackend([GOOD])
    backend = CachingBackend(inner, tmp_path)
    llm = StructuredLLM(backend)

    first = await llm.structured("s", "u", Places)
    second = await llm.structured("s", "u", Places)

    assert len(inner.requests) == 1
    assert first.usage.cached is False
    assert second.usage.cached is True
    assert second.value == first.value


async def test_openai_compat_backend_parses_response_and_usage() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": GOOD}}],
                "usage": {"prompt_tokens": 42, "completion_tokens": 7},
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    backend = OpenAICompatBackend("http://llm:11434/v1/", "qwen", api_key="k", client=client)
    completion = await backend.complete([{"role": "user", "content": "hi"}])

    assert seen["url"] == "http://llm:11434/v1/chat/completions"
    assert seen["auth"] == "Bearer k"
    assert seen["body"]["model"] == "qwen"  # type: ignore[index]
    assert completion.usage.prompt_tokens == 42
    assert completion.usage.completion_tokens == 7


async def test_openai_compat_backend_wraps_http_errors() -> None:
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    backend = OpenAICompatBackend("http://llm/v1", "qwen", client=client)
    with pytest.raises(LLMError):
        await backend.complete([{"role": "user", "content": "hi"}])


async def test_image_is_attached_to_the_original_user_message_on_every_retry() -> None:
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "invalid" if len(bodies) == 1 else GOOD}}],
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        backend = OpenAICompatBackend(
            "http://local/v1",
            "vision",
            client=client,
            image_data_url="data:image/png;base64,YQ==",
        )
        result = await StructuredLLM(backend).structured("Extract.", "Read the image.", Places)
    assert result.usage.attempts == 2
    for body in bodies:
        messages = body["messages"]
        assert isinstance(messages, list)
        assert messages[1]["content"][1]["image_url"]["url"] == "data:image/png;base64,YQ=="
        assert messages[0]["content"].startswith("Extract.")


async def test_provider_refusal_is_an_explicit_llm_error() -> None:
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda r: httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
        )
    ) as client:
        backend = OpenAICompatBackend("http://local/v1", "vision", client=client)
        with pytest.raises(LLMError):
            await backend.complete([{"role": "user", "content": "Read image"}])


@pytest.mark.parametrize("vision", [False, True])
async def test_factories_honor_configured_provider_timeout(
    vision: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client_type = httpx.AsyncClient
    timeouts: list[float] = []

    def make_client(*, timeout: float) -> httpx.AsyncClient:
        timeouts.append(timeout)
        return client_type(
            timeout=timeout,
            transport=httpx.MockTransport(
                lambda r: httpx.Response(200, json={"choices": [{"message": {"content": GOOD}}]})
            ),
        )

    monkeypatch.setattr("app.providers.openai_compat.httpx.AsyncClient", make_client)
    config = Settings(
        llm_timeout_seconds=600,
        llm_cache_dir=str(tmp_path),
        llm_vision_model="test-vision",
    )
    llm = build_vision_llm(b"image", "image/png", config) if vision else build_llm(config)
    result = await llm.structured("Extract.", "Test.", Places)
    assert result.value.places[0].name == "Senso-ji"
    assert timeouts == [600]
