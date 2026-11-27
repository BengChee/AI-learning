from app.providers.llm import Completion, Messages, Usage


class FakeBackend:
    """Returns queued replies in order and records every request, for deterministic tests."""

    model = "fake-model"

    def __init__(self, replies: list[str]) -> None:
        self._replies = list(replies)
        self.requests: list[Messages] = []

    async def complete(self, messages: Messages) -> Completion:
        self.requests.append(messages)
        text = self._replies.pop(0)
        return Completion(
            text=text, usage=Usage(model=self.model, prompt_tokens=10, completion_tokens=5)
        )
