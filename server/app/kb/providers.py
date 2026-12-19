import asyncio

import httpx

from app.engine import llm
from app.kb.schemas import strict_json

ASK_TIMEOUT = 1.5
VISION_TIMEOUT = 3.0


async def json_response(
    provider: llm.Provider,
    prompt: str,
    *,
    timeout: float,
    image: str | None = None,
) -> dict | None:
    timeout = llm.timeout_for(provider, timeout)
    try:
        async with asyncio.timeout(timeout):
            answer = await llm.ask(
                provider, prompt, timeout=timeout, image_base64=image
            )
            if not isinstance(answer, str) or len(answer) > 40_000:
                return None
            data = strict_json(answer)
            return data if isinstance(data, dict) else None
    except (
        TimeoutError,
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        RecursionError,
    ):
        return None
