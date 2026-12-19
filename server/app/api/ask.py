from uuid import UUID

from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from app.db import SessionKey
from app.engine import llm
from app.errors import AppError
from app.kb.answer import AskRequest
from app.kb.assistance import (
    apply_model,
    apply_recommendation,
    model_proposal,
    rewrite_ids,
    rewrite_scene,
)
from app.kb.threads import commit_turn, delete_thread, prepare, read_thread

router = APIRouter(prefix="/ask")


@router.post("")
async def ask(request: Request, payload: AskRequest, session: SessionKey) -> dict:
    engine = request.app.state.engine
    config = llm.provider()
    for attempt in range(3):
        plan = await run_in_threadpool(prepare, engine, session, payload)
        if isinstance(plan, dict):
            return plan
        blocks, mode = plan.blocks, "rules"
        if (
            config
            and attempt == 0
            and (proposal := await model_proposal(config, payload, plan))
        ):
            model, context = proposal
            scene = rewrite_scene(model, context)
            ids = [] if scene else rewrite_ids(model, context)
            if ids or scene:
                rewritten = await run_in_threadpool(
                    prepare, engine, session, payload, ids, scene
                )
                if isinstance(rewritten, dict):
                    return rewritten
                if (
                    rewritten.snapshot.epoch != plan.snapshot.epoch
                    or rewritten.version != plan.version
                    or rewritten.state["image_version"] != plan.state["image_version"]
                ):
                    continue
                if rewritten.blocks != plan.blocks or rewritten.state != plan.state:
                    plan, blocks, mode = rewritten, rewritten.blocks, "llm_assisted"
                    apply_recommendation(plan, blocks, model, context)
                else:
                    blocks, mode = apply_model(plan, model, context)
            else:
                blocks, mode = apply_model(plan, model, context)
        result = await run_in_threadpool(
            commit_turn,
            engine,
            session,
            payload,
            plan,
            blocks,
            mode,
        )
        if result:
            return result
    raise AppError(409, "thread_conflict", "资料或问答有更新，请重试这条问题。")


@router.get("/threads/{id}")
def get(request: Request, id: UUID, session: SessionKey) -> dict:
    return read_thread(request.app.state.engine, session, str(id))


@router.delete("/threads/{id}", status_code=204)
def delete(request: Request, id: UUID, session: SessionKey) -> Response:
    delete_thread(request.app.state.engine, session, str(id))
    return Response(status_code=204)
