"""Check the public sample from a clean installation with no provider keys."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_demo_first_run(monkeypatch, tmp_path: Path, caplog):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'first.db'}")
    monkeypatch.setattr("app.main.VAR", tmp_path)
    monkeypatch.delenv("WEMUSE_LLM", raising=False)
    for _ in range(2):
        with TestClient(app) as client:
            assert len(client.get("/api/brands").json()["data"]) == 8
            assert len(client.get("/api/kb/looks").json()["data"]) == 6
            assert len(client.get("/api/kb/topics").json()["data"]) == 3
            feed = client.get("/api/feed").json()
            assert feed["hero"] and len(feed["hot_queries"]) == 5
            for prompt in feed["hot_queries"]:
                r = client.post("/api/ask", json={"query": prompt["query"]})
                assert r.status_code == 200
                data = r.json()
                assert data["mode"] == "rules"
                blocks = data["blocks"]
                assert any(
                    b["type"] in {"look_breakdown", "brand_profile", "topic"} for b in blocks
                )
                assert blocks[-1]["type"] == "citations"
                assert blocks[-1]["items"]
    assert "KB seed" not in caplog.text
