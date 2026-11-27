import os

import pytest
from pydantic import BaseModel

from app.providers.factory import build_llm

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LIVE") != "1", reason="live LLM test; set RUN_LIVE=1 with a running server"
)


class Answer(BaseModel):
    city: str


async def test_live_structured_call() -> None:
    result = await build_llm().structured(
        "Answer the question.", "What is the capital of Japan?", Answer
    )
    assert "tokyo" in result.value.city.lower()
