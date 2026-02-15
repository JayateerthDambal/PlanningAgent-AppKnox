from __future__ import annotations

import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class LLMConfig(BaseModel):
    provider: str = Field(default_factory=lambda: os.getenv("LLM_PROVIDER", "openai"))
    model: str = Field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o-mini"))
    # Accept both naming conventions — OPENAI_API_KEY is the SDK standard, LLM_API_KEY is ours
    api_key: str = Field(
        default_factory=lambda: os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    )
    # base_url is only relevant for ollama (or other local providers)
    base_url: str = Field(default_factory=lambda: os.getenv("LLM_BASE_URL") or "")
    temperature: float = Field(
        default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0.2"))
    )


class AppConfig(BaseModel):
    db_path: str = Field(default_factory=lambda: os.getenv("APP_DB_PATH", "planning_agent.db"))
    token_limit: int = 8000
    compression_threshold: float = 0.80  # compress when we hit 80% of limit
    recent_message_window: int = 6
    llm: LLMConfig = Field(default_factory=LLMConfig)


_config: AppConfig | None = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = AppConfig()
    return _config
