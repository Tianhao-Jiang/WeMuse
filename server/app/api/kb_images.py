from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.db import SessionKey
from app.engine.parse import (
    MAX_IMAGE_BYTES,
    color_name,
    decode_image,
    quantized_palette,
)
from app.errors import AppError
from app.kb.garment_text import brand_hint
from app.kb.images import (
    ImagePatch,
    delete_image,
    garment_palette,
    infer_items,
    outer_palette,
    palette_items,
    patch_image,
    save_image,
    single_fallback,
)
from app.kb.projection import unique

router = APIRouter(prefix="/kb/images")
MAX_FORM_BYTES = MAX_IMAGE_BYTES + 64 * 1024


class ImageFormTooLarge(MultiPartException):
    pass


class ImageForm(MultiPartParser):
    # Starlette's default threshold would spill an accepted upload to disk.
    spool_max_size = MAX_FORM_BYTES


async def bounded_stream(request: Request) -> AsyncIterator[bytes]:
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_FORM_BYTES:
            raise ImageFormTooLarge("image too large")
        yield chunk


async def upload_bytes(request: Request) -> tuple[bytes, bool, bool]:
    if request.headers.get("content-type", "").split(";")[0].lower() != "multipart/form-data":
        raise AppError(415, "invalid_content_type", "请用表单上传一张图片。")
    length = request.headers.get("content-length", "")
    if length.isdecimal() and int(length) > MAX_FORM_BYTES:
        raise AppError(413, "image_too_large", "图片不能超过 8 MB。")
    try:
        parsed = await ImageForm(
            request.headers,
            bounded_stream(request),
            max_files=1,
            max_fields=2,
            max_part_size=32,
        ).parse()
    except ImageFormTooLarge as exc:
        raise AppError(413, "image_too_large", "图片不能超过 8 MB。") from exc
    except MultiPartException as exc:
        raise AppError(422, "invalid_form", "请检查上传表单。") from exc
    try:
        file = parsed.get("file")
        if not isinstance(file, UploadFile):
            raise AppError(422, "missing_file", "请在 file 字段上传图片。")
        if file.content_type not in {
            "image/jpeg",
            "image/png",
            "image/webp",
            "application/octet-stream",
        }:
            raise AppError(415, "invalid_image", "请上传 JPG、PNG 或 WebP 图片。")
        raw = await file.read(MAX_IMAGE_BYTES + 1)
        if len(raw) > MAX_IMAGE_BYTES:
            raise AppError(413, "image_too_large", "图片不能超过 8 MB。")

        def flag(name: str) -> bool:
            values = parsed.getlist(name)
            if not values:
                return False
            if len(values) == 1 and isinstance(values[0], str):
                value = values[0].lower()
                if value in {"true", "false", "1", "0", "on", "off"}:
                    return value in {"true", "1", "on"}
            raise AppError(422, "validation_error", "请检查识图表单字段。")

        return raw, flag("allow_external"), flag("single_item")
    finally:
        await parsed.close()


@router.post("/parse")
async def parse(request: Request, session: SessionKey) -> dict:
    raw, allow_external, single_item = await upload_bytes(request)
    rgb = await run_in_threadpool(decode_image, raw, max_side=1280)
    del raw
    palette = unique(
        await run_in_threadpool(garment_palette if single_item else quantized_palette, rgb)
    )
    items = await infer_items(rgb, allow_external, single_color=palette[0] if single_item else None)
    mode = "vlm" if items else "palette"
    if not items and single_item:
        mode, items = await run_in_threadpool(single_fallback, rgb, palette[0])
    elif not items:
        items = await run_in_threadpool(palette_items, rgb, palette)
    if single_item and items[0]["category"] == "outer":
        palette = await run_in_threadpool(outer_palette, rgb, palette)
        items[0]["colors"] = [{"name": color_name(palette[0]), "hex": palette[0]}]
    if single_item:
        items[0]["brand_hint"] = await run_in_threadpool(brand_hint, request.app.state.engine, rgb)
        if items[0]["brand_hint"] and mode == "local":
            items[0]["details"] = [d for d in items[0]["details"] if d != "纯色"]
    return await run_in_threadpool(
        save_image, request.app.state.engine, session, palette, items, mode
    )


@router.patch("/{id}")
def patch(request: Request, id: UUID, body: ImagePatch, session: SessionKey) -> dict:
    return patch_image(request.app.state.engine, session, str(id), body)


@router.delete("/{id}", status_code=204)
def delete(request: Request, id: UUID, session: SessionKey) -> Response:
    delete_image(request.app.state.engine, session, str(id))
    return Response(status_code=204)
