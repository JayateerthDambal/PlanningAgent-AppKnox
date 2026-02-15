from __future__ import annotations

from openai import OpenAI

from app.config import LLMConfig, get_config


def build_openai_client() -> OpenAI:
    cfg = get_config().llm
    return _client_from_config(cfg)


def _client_from_config(cfg: LLMConfig) -> OpenAI:
    if cfg.provider == "openai":
        return OpenAI(api_key=cfg.api_key, base_url="https://api.openai.com/v1")

    if cfg.provider == "ollama":
        if not cfg.base_url:
            raise ValueError(
                "LLM_BASE_URL must be set when LLM_PROVIDER=ollama (e.g. http://localhost:11434/v1)"
            )
        # ollama doesn't care about the key, but the SDK requires one
        return OpenAI(api_key=cfg.api_key or "ollama", base_url=cfg.base_url)

    raise ValueError(f"Unsupported LLM_PROVIDER: '{cfg.provider}'. Use 'openai' or 'ollama'.")
