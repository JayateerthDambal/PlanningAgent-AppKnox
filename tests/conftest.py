import os
import tempfile

import pytest

# Point DB at a temp file so tests never clobber the real DB
@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    db = str(tmp_path / "test.db")
    monkeypatch.setenv("APP_DB_PATH", db)

    # Reset cached config so it picks up the new env var
    import app.config as cfg_mod
    cfg_mod._config = None

    from app.persistence import init_db
    init_db()
    yield
    cfg_mod._config = None
