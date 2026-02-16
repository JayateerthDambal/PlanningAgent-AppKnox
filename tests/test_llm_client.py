import pytest
from openai import OpenAI


def test_build_client_openai_returns_instance(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-key")
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.llm_client import build_openai_client
    client = build_openai_client()
    assert isinstance(client, OpenAI)
    cfg_mod._config = None


def test_build_client_openai_has_no_custom_base_url(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "sk-test")
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.llm_client import build_openai_client
    client = build_openai_client()
    # SDK leaves base_url empty when using the default — no local endpoint was injected
    assert "localhost" not in str(client.base_url)
    cfg_mod._config = None


def test_build_client_ollama_uses_base_url(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:11434/v1")
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.llm_client import build_openai_client
    client = build_openai_client()
    assert "localhost" in str(client.base_url)
    cfg_mod._config = None


def test_build_client_ollama_raises_without_base_url(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.llm_client import build_openai_client
    with pytest.raises(ValueError, match="LLM_BASE_URL"):
        build_openai_client()
    cfg_mod._config = None


def test_build_client_unsupported_provider_raises(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "cohere")
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.llm_client import build_openai_client
    with pytest.raises(ValueError, match="Unsupported LLM_PROVIDER"):
        build_openai_client()
    cfg_mod._config = None
