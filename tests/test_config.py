import pytest
from app.config import AppConfig, LLMConfig


def test_default_db_path(monkeypatch):
    monkeypatch.delenv("APP_DB_PATH", raising=False)
    import app.config as cfg_mod
    cfg_mod._config = None
    cfg = cfg_mod.get_config()
    assert cfg.db_path == "planning_agent.db"
    cfg_mod._config = None


def test_custom_db_path(monkeypatch):
    monkeypatch.setenv("APP_DB_PATH", "/tmp/custom.db")
    import app.config as cfg_mod
    cfg_mod._config = None
    cfg = cfg_mod.get_config()
    assert cfg.db_path == "/tmp/custom.db"
    cfg_mod._config = None


def test_token_limit():
    cfg = AppConfig()
    assert cfg.token_limit == 8000


def test_llm_defaults():
    cfg = LLMConfig(api_key="sk-test")
    assert cfg.model == "gpt-4o-mini"
    assert cfg.temperature == 0.2
