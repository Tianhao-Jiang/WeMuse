from uuid import uuid4

from fastapi import APIRouter, Request
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.types import Message

from app.catalog import REFERENCES
from app.db import VAR
from app.engine.parse import MAX_IMAGE_BYTES, image_reference, preset_reference
from app.errors import AppError
from app.models import ParsedReference, Reference, ReferenceRequest

router = APIRouter(prefix="/references", tags=["references"])
MAX_FORM_BYTES = MAX_IMAGE_BYTES + 64 * 1024


@router.get("")
def references() -> list[Reference]:
    return list(REFERENCES.values())


def parse_upload(raw: bytes) -> ParsedReference:
    result = image_reference(raw)
    (VAR / "uploads" / uuid4().hex).write_bytes(raw)
    return result


@router.post("/parse")
async def parse(request: Request) -> ParsedReference:
    content_type = request.headers.get("content-type", "").split(";")[0].lower()
    if content_type == "application/json":
        try:
            payload = ReferenceRequest.model_validate(await request.json())
        except (ValueError, ValidationError) as exc:
            raise AppError(422, "validation_error", "请提供参考图编号。") from exc
        return preset_reference(payload.reference_id)
    if content_type != "multipart/form-data":
        raise AppError(415, "invalid_content_type", "请上传图片或提供参考图编号。")
    raw_length = request.headers.get("content-length", "")
    if raw_length.isdecimal() and int(raw_length) > MAX_FORM_BYTES:
        raise AppError(413, "image_too_large", "图片不能超过 8 MB。")
    length = 0

    async def bounded_receive() -> Message:
        nonlocal length
        message = await request.receive()
        length += len(message.get("body", b""))
        if length > MAX_FORM_BYTES:
            raise AppError(413, "image_too_large", "图片不能超过 8 MB。")
        return message

    buffered = Request(request.scope, receive=bounded_receive)
    async with buffered.form(max_files=1, max_fields=0) as form:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise AppError(422, "missing_file", "请在 file 字段上传图片。")
        if upload.content_type not in {
            "image/jpeg",
            "image/png",
            "image/webp",
            "application/octet-stream",
        }:
            raise AppError(415, "invalid_image", "请上传 JPG、PNG 或 WebP 图片。")
        raw = await upload.read(MAX_IMAGE_BYTES + 1)
        if len(raw) > MAX_IMAGE_BYTES:
            raise AppError(413, "image_too_large", "图片不能超过 8 MB。")
        return await run_in_threadpool(parse_upload, raw)
