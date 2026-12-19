import asyncio
import json

import httpx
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

    async def ask(config, prompt, *, timeout):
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

    async def ask(config, prompt, *, timeout):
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


@pytest.mark.parametrize(
    ("base_url", "expected"),
    [
        (None, "https://api.openai.com/v1/chat/completions"),
        ("https://llm.example.test/compatible-mode/v1/", "https://llm.example.test/compatible-mode/v1/chat/completions"),
    ],
)
def test_openai_compatible_base_url(monkeypatch, base_url, expected):
    monkeypatch.setenv("WEMUSE_LLM", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "demo-test")
    monkeypatch.setenv("WEMUSE_OPENAI_MODEL", "demo-model")
    if base_url is None:
        monkeypatch.delenv("WEMUSE_OPENAI_BASE_URL", raising=False)
    else:
        monkeypatch.setenv("WEMUSE_OPENAI_BASE_URL", base_url)
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["model"] = json.loads(request.content)["model"]
        seen["auth"] = request.headers["authorization"]
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"choices":[0]}'}}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        llm.httpx,
        "AsyncClient",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    config = llm.provider()
    assert config is not None
    assert asyncio.run(llm.ask(config, "ping")) == '{"choices":[0]}'
    assert seen == {"url": expected, "model": "demo-model", "auth": "Bearer demo-test"}


def test_timeout_override_ignores_bad_values(monkeypatch):
    from app.engine import llm

    provider = llm.Provider("openai", "m", "")
    monkeypatch.setenv("WEMUSE_LLM_TIMEOUT", "60s")
    assert llm.timeout_for(provider, 1.5) == 1.5
    monkeypatch.setenv("WEMUSE_LLM_TIMEOUT", "5")
    assert llm.timeout_for(provider, 1.5) == 5.0
