import base64
from pathlib import Path

from app.config import Settings, settings
from app.providers.llm import CachingBackend, LLMProvider, StructuredLLM
from app.providers.openai_compat import OpenAICompatBackend


class VisionNotConfigured(Exception):
    pass


def build_vision_llm(image: bytes, media_type: str, config: Settings = settings) -> LLMProvider:
    if not config.llm_vision_model:
        raise VisionNotConfigured(
            "Configure LLM_VISION_MODEL with an installed vision-capable model."
        )
    # Booking images and replies must not enter the disk response cache.
    backend = OpenAICompatBackend(
        config.llm_base_url,
        config.llm_vision_model,
        config.llm_api_key,
        timeout=config.llm_timeout_seconds,
        image_data_url=f"data:{media_type};base64,{base64.b64encode(image).decode('ascii')}",
    )
    return StructuredLLM(backend)


def build_llm(config: Settings = settings) -> LLMProvider:
    backend = CachingBackend(
        OpenAICompatBackend(
            config.llm_base_url,
            config.llm_model,
            config.llm_api_key,
            timeout=config.llm_timeout_seconds,
        ),
        Path(config.llm_cache_dir),
    )
    return StructuredLLM(backend)
