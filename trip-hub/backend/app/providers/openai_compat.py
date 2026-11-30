import time

import httpx

from app.providers.llm import Completion, LLMError, Messages, Usage


class OpenAICompatBackend:
    """Any server exposing POST {base_url}/chat/completions: Ollama, OpenAI, Gemini, Azure."""

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        client: httpx.AsyncClient | None = None,
        timeout: float = 120.0,
        image_data_url: str | None = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        self.model = model
        self._headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = client
        self._timeout = timeout
        self._image_data_url = image_data_url

    async def complete(self, messages: Messages) -> Completion:
        wire_messages: list[dict[str, object]] = [dict(message) for message in messages]
        if self._image_data_url:
            for message in wire_messages:
                if message["role"] == "user":
                    message["content"] = [
                        {"type": "text", "text": message["content"]},
                        {"type": "image_url", "image_url": {"url": self._image_data_url}},
                    ]
                    break
        payload = {
            "model": self.model,
            "messages": wire_messages,
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        started = time.perf_counter()
        try:
            if self._client is not None:
                response = await self._client.post(self._url, json=payload, headers=self._headers)
            else:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    response = await client.post(self._url, json=payload, headers=self._headers)
            response.raise_for_status()
            data = response.json()
            text = data["choices"][0]["message"]["content"]
            if not isinstance(text, str):
                raise TypeError("provider returned no text content")
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as err:
            raise LLMError(f"LLM request to {self._url} failed: {err}") from err

        token_usage = data.get("usage") or {}
        return Completion(
            text=text,
            usage=Usage(
                model=self.model,
                prompt_tokens=token_usage.get("prompt_tokens", 0),
                completion_tokens=token_usage.get("completion_tokens", 0),
                latency_ms=(time.perf_counter() - started) * 1000,
            ),
        )
