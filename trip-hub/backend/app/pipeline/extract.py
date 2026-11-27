from app.pipeline.prompts import EXTRACT_SYSTEM
from app.providers.llm import LLMProvider, LLMResult, Usage
from app.schemas.place import ExtractionResult


async def extract_places(source: str, llm: LLMProvider) -> LLMResult[ExtractionResult]:
    """Stage 1: turn one raw itinerary into structured place candidates."""
    text = source.strip()
    if not text:
        return LLMResult(value=ExtractionResult(places=[]), usage=Usage(attempts=0))
    return await llm.structured(EXTRACT_SYSTEM, text, ExtractionResult)
