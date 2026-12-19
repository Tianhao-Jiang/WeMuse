import asyncio
import json
import os
from dataclasses import dataclass
from typing import Literal

import httpx

from app.catalog import SHAPE_LABELS, STYLE_LABELS
from app.models import Look

TIMEOUT_SECONDS = 8


@dataclass(frozen=True)
class Provider:
    name: Literal["openai", "gemini"]
    model: str
    key: str
    base_url: str = ""


def provider() -> Provider | None:
    return configured_provider(os.getenv("WEMUSE_LLM", ""))


def configured_provider(
    name: str, model_override: str | None = None
) -> Provider | None:
    match name.lower().strip():
        case "openai" | "openai_compat" if key := os.getenv("OPENAI_API_KEY"):
            # Any OpenAI-compatible chat endpoint works, so domestic providers can be swapped in.
            base_url = (
                os.getenv("WEMUSE_OPENAI_BASE_URL") or "https://api.openai.com/v1"
            )
            model = model_override or os.getenv("WEMUSE_OPENAI_MODEL", "gpt-4.1-mini")
            return Provider("openai", model, key, base_url.rstrip("/"))
        case "gemini" if key := os.getenv("GEMINI_API_KEY") or os.getenv(
            "GOOGLE_API_KEY"
        ):
            return Provider(
                "gemini",
                model_override or os.getenv("WEMUSE_GEMINI_MODEL", "gemini-2.5-flash"),
                key,
            )
        case _:
            return None


def timeout_for(config: Provider, default: float) -> float:
    fallback = default
    try:
        value = float(os.getenv("WEMUSE_LLM_TIMEOUT") or fallback)
    except ValueError:
        return fallback
    return value if value > 0 else fallback


async def ask(
    config: Provider,
    prompt: str,
    *,
    timeout: float | None = None,
    image_base64: str | None = None,
) -> str:
    async with httpx.AsyncClient(
        timeout=TIMEOUT_SECONDS if timeout is None else timeout
    ) as client:
        if config.name == "openai":
            content = (
                prompt
                if not image_base64
                else [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"},
                    },
                ]
            )
            result = await client.post(
                f"{config.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {config.key}"},
                json={
                    "model": config.model,
                    "messages": [{"role": "user", "content": content}],
                    "response_format": {"type": "json_object"},
                },
            )
            result.raise_for_status()
            return result.json()["choices"][0]["message"]["content"]
        parts = [{"text": prompt}]
        if image_base64:
            parts.append(
                {"inline_data": {"mime_type": "image/jpeg", "data": image_base64}}
            )
        result = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{config.model}:generateContent",
            headers={"x-goog-api-key": config.key},
            json={
                "contents": [{"parts": parts}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
        )
        result.raise_for_status()
        return result.json()["candidates"][0]["content"]["parts"][0]["text"]


async def choose_titles(looks: list[Look]) -> bool:
    config = provider()
    if config is None:
        return False
    choices = []
    for look in looks:
        core = next(entry.item for entry in look.items if entry.role == "core")
        shape = SHAPE_LABELS[core.render.shape]
        style = STYLE_LABELS[look.target_style.key]
        choices.append(
            [
                look.title,
                f"{core.color.name}{shape} · {style}",
                f"{core.color.name}落点 · {shape}",
            ]
        )
    # Only catalog-derived strings enter the prompt or return to the client.
    prompt = "为每组搭配选一个最具体、自然的中文标题。返回 JSON 对象 choices，值为每组选择的 0 起始序号。\n"
    prompt += json.dumps(
        [
            {"formula": look.formula, "options": options}
            for look, options in zip(looks, choices)
        ],
        ensure_ascii=False,
    )
    try:
        seconds = timeout_for(config, TIMEOUT_SECONDS)
        async with asyncio.timeout(seconds):
            indexes = json.loads(await ask(config, prompt, timeout=seconds))["choices"]
        if (
            not isinstance(indexes, list)
            or len(indexes) != len(looks)
            or any(type(index) is not int or not 0 <= index < 3 for index in indexes)
        ):
            return False
    except (TimeoutError, httpx.HTTPError, ValueError, TypeError, KeyError, IndexError):
        return False
    titles = [options[index] for options, index in zip(choices, indexes)]
    if len(set(titles)) != len(titles):
        return False
    for look, title in zip(looks, titles):
        look.title = title
    return True
