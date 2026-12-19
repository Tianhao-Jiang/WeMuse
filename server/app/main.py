import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.api import (
    ask,
    catalog,
    discovery,
    kb,
    kb_images,
    looks,
    me,
    references,
    shopping,
)
from app.db import VAR, Base, connect
from app.errors import AppError
from app.kb.ingest import seed

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    (VAR / "uploads").mkdir(parents=True, exist_ok=True)
    engine = connect()
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            seed(db)
        app.state.engine = engine
        yield
    finally:
        engine.dispose()


app = FastAPI(title="WeMuse", version=catalog.VERSION, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-WeMuse-Session"],
)


def error_response(
    status: int, code: str, message: str, headers: dict | None = None
) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message}}, status, headers=headers
    )


@app.exception_handler(AppError)
async def app_error(_request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    position = ".".join(str(part) for part in exc.errors()[0]["loc"][1:])
    message = f"请检查字段「{position}」。" if position else "请检查请求参数。"
    return error_response(422, "validation_error", message)


@app.exception_handler(HTTPException)
async def http_error(_request: Request, exc: HTTPException) -> JSONResponse:
    code, message = {
        404: ("not_found", "没有找到这个地址。"),
        405: ("method_not_allowed", "这个地址不支持该请求方法。"),
    }.get(exc.status_code, ("request_error", "请求未能处理，请检查参数。"))
    return error_response(exc.status_code, code, message, exc.headers)


@app.exception_handler(Exception)
async def server_error(_request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unexpected error in WeMuse", exc_info=exc)
    return error_response(500, "server_error", "服务暂时无法完成请求，请重试。")


for router in (
    catalog.router,
    references.router,
    looks.router,
    me.router,
    discovery.router,
    kb.router,
    ask.router,
    kb_images.router,
    shopping.router,
):
    app.include_router(router, prefix="/api")
