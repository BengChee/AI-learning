from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://triphub:triphub@db:5432/triphub"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Any OpenAI-compatible server. Default targets a local Ollama.
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen2.5:7b-instruct"
    llm_vision_model: str = ""
    llm_api_key: str = ""
    llm_timeout_seconds: float = Field(default=120, gt=0, allow_inf_nan=False)
    llm_cache_dir: str = ".cache/llm"
    llm_input_usd_per_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    llm_output_usd_per_million: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # Store full prompts, raw replies and stage outputs per import run (includes pasted text).
    store_run_traces: bool = True

    # OpenRouteService key (free from openrouteservice.org); empty disables routing.
    ors_api_key: str = ""


settings = Settings()
