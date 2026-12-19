import asyncio
import logging
import math
import os

import httpx
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.kb.storage import digest, epoch, serialize_write
from app.kb.tables import ChunkRow, EmbeddingRow

logger = logging.getLogger(__name__)


def embedding_config() -> tuple[str, str, str, str] | None:
    provider = os.getenv("WEMUSE_EMBED_PROVIDER", "").strip().lower()
    model = os.getenv("WEMUSE_EMBED_MODEL", "").strip()
    key = os.getenv("WEMUSE_EMBED_API_KEY")
    if provider in {"openai", "openai_compat", "dashscope"}:
        key = key or os.getenv(
            "DASHSCOPE_API_KEY" if provider == "dashscope" else "OPENAI_API_KEY"
        )
        default = (
            "https://dashscope.aliyuncs.com/compatible-mode/v1"
            if provider == "dashscope"
            else os.getenv("WEMUSE_OPENAI_BASE_URL") or "https://api.openai.com/v1"
        )
    elif provider == "gemini":
        key = key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        default = "https://generativelanguage.googleapis.com/v1beta"
    else:
        return None
    base = os.getenv("WEMUSE_EMBED_BASE_URL", default).rstrip("/")
    return (provider, model, key, base) if model and key and base else None


def checked_vectors(
    values: object, size: int, dimensions: int | None
) -> list[list[float]]:
    if not isinstance(values, list) or len(values) != size:
        raise ValueError("invalid embedding count")
    result = []
    for vector in values:
        if not isinstance(vector, list) or not 1 <= len(vector) <= 4096:
            raise ValueError("invalid embedding size")
        if dimensions is None:
            dimensions = len(vector)
        if len(vector) != dimensions or not all(
            type(value) in (int, float) and math.isfinite(value) for value in vector
        ):
            raise ValueError("invalid embedding")
        length = math.hypot(*vector)
        if not length or not math.isfinite(length):
            raise ValueError("invalid embedding norm")
        result.append([value / length for value in vector])
    return result


async def embed_documents(
    config: tuple[str, str, str, str],
    chunks: list[str],
    dims: int | None,
) -> list[list[float]]:
    provider, model, key, base = config
    result = []
    async with httpx.AsyncClient(timeout=5.0) as client:
        for offset in range(0, len(chunks), 10):
            batch = chunks[offset : offset + 10]
            async with asyncio.timeout(5):
                if provider == "gemini":
                    response = await client.post(
                        f"{base}/models/{model}:batchEmbedContents",
                        headers={"x-goog-api-key": key},
                        json={
                            "requests": [
                                {
                                    "model": f"models/{model}",
                                    "content": {"parts": [{"text": value}]},
                                    "taskType": "RETRIEVAL_DOCUMENT",
                                    **({"outputDimensionality": dims} if dims else {}),
                                }
                                for value in batch
                            ]
                        },
                    )
                    response.raise_for_status()
                    raw = [row["values"] for row in response.json()["embeddings"]]
                else:
                    response = await client.post(
                        f"{base}/embeddings",
                        headers={"Authorization": f"Bearer {key}"},
                        json={
                            "model": model,
                            "input": batch,
                            **({"dimensions": dims} if dims else {}),
                        },
                    )
                    response.raise_for_status()
                    rows = sorted(response.json()["data"], key=lambda row: row["index"])
                    if [row["index"] for row in rows] != list(range(len(batch))):
                        raise ValueError("invalid embedding indexes")
                    raw = [row["embedding"] for row in rows]
            vectors = checked_vectors(raw, len(batch), dims)
            dims = len(vectors[0])
            result.extend(vectors)
    return result


def reindex_embeddings(db: Session) -> int:
    config = embedding_config()
    if not config:
        return 0
    version = epoch(db)
    chunks = [
        (row.row_id, f"{row.title} {row.aliases_text} {row.body}".strip())
        for row in db.scalars(
            select(ChunkRow).where(ChunkRow.external).order_by(ChunkRow.row_id)
        )
    ]
    db.rollback()
    if not chunks:
        return 0
    try:
        dims = int(os.getenv("WEMUSE_EMBED_DIMENSIONS") or "0") or None
        if dims is not None and not 1 <= dims <= 4096:
            raise ValueError("invalid configured dimensions")
        vectors = asyncio.run(
            embed_documents(config, [chunk for _, chunk in chunks], dims)
        )
    except (
        TimeoutError,
        httpx.HTTPError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        OverflowError,
    ):
        logger.warning("KB embedding request failed; lexical index remains available")
        return 0
    serialize_write(db)
    if epoch(db) != version:
        db.rollback()
        logger.warning("KB changed while computing embeddings")
        return 0
    # A lexical rebuild may have run with the same epoch. Match the text as well as the row ID.
    current = {
        row.row_id: f"{row.title} {row.aliases_text} {row.body}".strip()
        for row in db.scalars(select(ChunkRow).where(ChunkRow.external))
    }
    key = f"{config[0]}:{config[1]}:{len(vectors[0])}:v1"
    db.execute(delete(EmbeddingRow).where(EmbeddingRow.embedding_key == key))
    rows = [
        EmbeddingRow(
            row_id=row_id,
            embedding_key=key,
            dimensions=len(vector),
            text_hash=digest(chunk),
            embedding=vector,
        )
        for (row_id, chunk), vector in zip(chunks, vectors, strict=True)
        if current.get(row_id) == chunk
    ]
    db.add_all(rows)
    db.commit()
    return len(rows)
