from pathlib import Path

from app.config import Settings, settings
from app.providers.llm import CachingBackend, LLMProvider, StructuredLLM
from app.providers.openai_compat import OpenAICompatBackend


def build_llm(config: Settings = settings) -> LLMProvider:
    backend = CachingBackend(
        OpenAICompatBackend(config.llm_base_url, config.llm_model, config.llm_api_key),
        Path(config.llm_cache_dir),
    )
    return StructuredLLM(backend)
