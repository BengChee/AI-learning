import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

M = TypeVar("M", bound=BaseModel)

Messages = list[dict[str, str]]


class LLMError(Exception):
    """The model call failed or never produced output matching the schema."""


class Usage(BaseModel):
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0
    cached: bool = False
    attempts: int = 1


class Completion(BaseModel):
    text: str
    usage: Usage


@dataclass
class LLMResult(Generic[M]):  # noqa: UP046  (reuse the shared TypeVar bound)
    value: M
    usage: Usage


class ChatBackend(Protocol):
    """Raw chat transport: messages in, text out. No schema logic lives here."""

    model: str

    async def complete(self, messages: Messages) -> Completion: ...


class LLMProvider(Protocol):
    async def structured(self, system: str, user: str, schema: type[M]) -> LLMResult[M]: ...


def extract_json(text: str) -> str:
    """Pull the JSON object out of a reply that may be wrapped in code fences or prose."""
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else text
    start, end = candidate.find("{"), candidate.rfind("}")
    if start == -1 or end < start:
        raise ValueError("no JSON object found in model reply")
    return candidate[start : end + 1]


class StructuredLLM:
    """Turns a ChatBackend into schema-validated output, retrying with the validation error."""

    def __init__(self, backend: ChatBackend, max_retries: int = 2) -> None:
        self._backend = backend
        self._max_retries = max_retries

    async def structured(self, system: str, user: str, schema: type[M]) -> LLMResult[M]:
        schema_json = json.dumps(schema.model_json_schema())
        messages: Messages = [
            {
                "role": "system",
                "content": (
                    f"{system}\n\nRespond with a single JSON object that matches this "
                    f"JSON Schema, and nothing else:\n{schema_json}"
                ),
            },
            {"role": "user", "content": user},
        ]
        usage = Usage(model=self._backend.model, attempts=0)
        last_error: Exception | None = None

        for _ in range(self._max_retries + 1):
            completion = await self._backend.complete(messages)
            usage.attempts += 1
            usage.prompt_tokens += completion.usage.prompt_tokens
            usage.completion_tokens += completion.usage.completion_tokens
            usage.latency_ms += completion.usage.latency_ms
            usage.cached = completion.usage.cached and usage.attempts == 1

            try:
                value = schema.model_validate_json(extract_json(completion.text))
            except (ValidationError, ValueError) as err:
                last_error = err
                messages = [
                    *messages,
                    {"role": "assistant", "content": completion.text},
                    {
                        "role": "user",
                        "content": (
                            f"Your reply was invalid: {err}\n"
                            "Reply again with only the corrected JSON object."
                        ),
                    },
                ]
            else:
                return LLMResult(value=value, usage=usage)

        raise LLMError(f"No valid output after {usage.attempts} attempts: {last_error}")


class CachingBackend:
    """Replays identical requests from disk; makes reruns, tests and evals free and repeatable."""

    def __init__(self, backend: ChatBackend, cache_dir: Path) -> None:
        self._backend = backend
        self._cache_dir = cache_dir
        self.model = backend.model

    def _path(self, messages: Messages) -> Path:
        key = json.dumps({"model": self.model, "messages": messages}, sort_keys=True)
        return self._cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    async def complete(self, messages: Messages) -> Completion:
        path = self._path(messages)
        if path.exists():
            cached = Completion.model_validate_json(path.read_text(encoding="utf-8"))
            cached.usage = cached.usage.model_copy(update={"cached": True, "latency_ms": 0.0})
            return cached
        completion = await self._backend.complete(messages)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(completion.model_dump_json(), encoding="utf-8")
        return completion
