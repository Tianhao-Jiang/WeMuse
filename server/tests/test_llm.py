import asyncio

import pytest

from app.editorial import deck
from app.engine import llm


def test_llm_disabled_without_key(monkeypatch):
    monkeypatch.setenv("WEMUSE_LLM", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert llm.provider() is None
    assert not asyncio.run(llm.choose_titles([deck()["deck_01"].look.model_copy()]))


@pytest.mark.parametrize("mode", ["timeout", "invalid", "valid"])
def test_llm_uses_safe_catalog_options_or_rules(monkeypatch, mode):
    monkeypatch.setenv("WEMUSE_LLM", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "demo-test")
    monkeypatch.setattr(llm, "TIMEOUT_SECONDS", 0.02)

    async def ask(config, prompt):
        assert config.name == "gemini"
        assert "石墨线条" not in prompt
        if mode == "timeout":
            await asyncio.sleep(1)
        if mode == "invalid":
            return '{"choices":[3]}'
        return '{"choices":[1]}'

    monkeypatch.setattr(llm, "ask", ask)
    look = deck()["deck_01"].look.model_copy()
    before = look.title
    enabled = asyncio.run(llm.choose_titles([look]))
    assert enabled is (mode == "valid")
    assert (look.title != before) is enabled


def test_stream_commits_titles_before_publishing(client, generation, monkeypatch):
    import json

    monkeypatch.setenv("WEMUSE_LLM", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "demo-test")
    monkeypatch.setenv("WEMUSE_STREAM_DELAY_MS", "2")

    async def ask(config, prompt):
        assert config.name == "openai"
        return '{"choices":[2,2,2]}'

    monkeypatch.setattr(llm, "ask", ask)
    assert client.get("/api/health").json()["engine"] == "llm"
    with client.stream("POST", "/api/looks/generate/stream", json=generation) as response:
        frames = response.read().decode().strip().split("\n\n")
    published = [
        json.loads(frame.split("\n", 1)[1].removeprefix("data: "))
        for frame in frames
        if frame.startswith("event: look\n")
    ]
    assert len(published) == 3
    for look in published:
        assert "落点" in look["title"]
        assert client.get(f"/api/looks/{look['id']}").json() == look
