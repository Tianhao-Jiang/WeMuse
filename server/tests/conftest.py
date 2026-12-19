from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import references
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("WEMUSE_STREAM_DELAY_MS", "0")
    monkeypatch.delenv("WEMUSE_LLM", raising=False)
    monkeypatch.setattr("app.main.VAR", tmp_path)
    monkeypatch.setattr("app.kb.ingest.SEED_DIR", tmp_path / "kb")
    monkeypatch.setattr(references, "VAR", tmp_path)
    with TestClient(app, headers={"X-WeMuse-Session": str(uuid4())}) as test_client:
        yield test_client


@pytest.fixture
def generation():
    return {
        "source": {"type": "scene", "scene": "commute"},
        "style_mix": {"urban_minimal": 0.55, "preppy": 0.25, "quiet_luxury": 0.20},
        "seed": 0,
    }
