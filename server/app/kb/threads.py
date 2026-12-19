from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.errors import AppError
from app.kb.answer import FOLLOWUP, AnswerDraft, AskRequest, SceneRewrite, build_answer
from app.kb.images import get_image
from app.kb.projection import Snapshot
from app.kb.storage import begin_read, digest, epoch, serialize_write, stamp, utc_now
from app.kb.tables import AskThread, AskTurn, ImageRow
from app.kb.views import Views

THREAD_TTL = timedelta(days=7)
TURN_LIMIT = 20


@dataclass
class TurnPlan:
    thread_id: str
    version: int
    prior: dict
    answer: AnswerDraft
    snapshot: Snapshot

    @property
    def blocks(self) -> list[dict]:
        return self.answer.blocks

    @property
    def state(self) -> dict:
        return self.answer.state


def active_thread(db: Session, session_id: str, thread_id: str, now: str) -> AskThread:
    thread = db.get(AskThread, thread_id)
    if not thread or thread.session_id != session_id or thread.expires_at <= now:
        raise AppError(404, "thread_not_found", "这段问答不存在或已过期。")
    return thread


def request_data(request: AskRequest) -> dict:
    return request.model_dump(mode="json", exclude_unset=True)


def request_hash(request: AskRequest) -> str:
    data = request_data(request)
    return digest(
        {
            "query": data["query"],
            "image_id": data.get("image_id"),
            "profile": data.get("profile") or {},
        }
    )


def answer_payload(turn: AskTurn, blocks: list[dict], mode: str = "rules") -> dict:
    return {
        "thread_id": turn.thread_id,
        "turn_id": turn.id,
        "as_of": turn.as_of,
        "mode": mode,
        "blocks": blocks,
    }


def image_for(
    db: Session,
    session_id: str,
    request: AskRequest,
    prior: dict,
    now: datetime,
) -> ImageRow | None:
    explicit = str(request.image_id) if request.image_id else None
    inherited = prior.get("image_id") if FOLLOWUP.search(request.query) else None
    image_id = explicit or inherited
    if not image_id:
        return None
    try:
        row = get_image(db, session_id, image_id, now)
    except AppError as exc:
        if explicit or exc.status != 404:
            raise
        return None
    return row


def render_turn(db: Session, turn: AskTurn, session_id: str) -> list[dict]:
    request = AskRequest.model_validate(turn.request)
    if turn.kb_epoch == epoch(db) and not (
        request.image_id or turn.prior.get("image_id")
    ):
        return turn.recipe["blocks"] if isinstance(turn.recipe, dict) else turn.recipe
    s = Snapshot(db, datetime.fromisoformat(turn.as_of))
    try:
        image = image_for(db, session_id, request, turn.prior, utc_now())
    except AppError as exc:
        if exc.status != 404:
            raise
        image = None
    return build_answer(
        db,
        Views(s),
        request,
        turn.prior,
        observations=image.observations["items"] if image else None,
    ).blocks


def find_replay(
    db: Session,
    session_id: str,
    request: AskRequest,
    thread: AskThread | None,
    now: str,
) -> dict | None:
    if not request.client_turn_id:
        return None
    client_id = str(request.client_turn_id)
    if thread is None:
        thread = db.scalar(
            select(AskThread).where(
                AskThread.session_id == session_id,
                AskThread.initial_client_turn_id == client_id,
                AskThread.expires_at > now,
            )
        )
        if thread is None:
            return None
        stmt = select(AskTurn).where(
            AskTurn.thread_id == thread.id, AskTurn.turn_no == 1
        )
    else:
        stmt = select(AskTurn).where(
            AskTurn.thread_id == thread.id,
            AskTurn.client_turn_id == client_id,
        )
    turn = db.scalar(stmt)
    if turn is None:
        if request.thread_id is None:
            raise AppError(409, "turn_conflict", "这条首轮问答已超出保留的明细。")
        return None
    if request_hash(request) != turn.request_hash:
        raise AppError(409, "turn_conflict", "这个轮次标识已用于另一条请求。")
    blocks = render_turn(db, turn, session_id)
    mode = (
        turn.recipe["mode"]
        if isinstance(turn.recipe, dict) and blocks is turn.recipe["blocks"]
        else "rules"
    )
    return answer_payload(turn, blocks, mode)


def prepare(
    engine: Engine,
    session_id: str,
    request: AskRequest,
    rewritten: list[str] | None = None,
    scene_rewrite: SceneRewrite | None = None,
) -> TurnPlan | dict:
    with Session(engine) as db:
        begin_read(db)
        s = Snapshot(db)
        now = utc_now()
        thread = (
            active_thread(db, session_id, str(request.thread_id), stamp(now))
            if request.thread_id
            else None
        )
        if replay := find_replay(db, session_id, request, thread, stamp(now)):
            return replay
        prior = thread.state if thread else {}
        image = image_for(db, session_id, request, prior, now)
        answer = build_answer(
            db,
            Views(s),
            request,
            prior,
            observations=image.observations["items"] if image else None,
            rewritten=rewritten,
            scene_rewrite=scene_rewrite,
        )
        answer.state["image_id"] = image.id if image else None
        answer.state["image_version"] = image.version if image else None
        return TurnPlan(
            thread.id if thread else str(uuid4()),
            thread.version if thread else 0,
            prior,
            answer,
            s,
        )


def purge_threads(db: Session, now: str) -> None:
    expired = select(AskThread.id).where(AskThread.expires_at <= now)
    db.execute(delete(AskTurn).where(AskTurn.thread_id.in_(expired)))
    db.execute(delete(AskThread).where(AskThread.expires_at <= now))


def commit_turn(
    engine: Engine,
    session_id: str,
    request: AskRequest,
    plan: TurnPlan,
    blocks: list[dict],
    mode: str,
) -> dict | None:
    with Session(engine) as db:
        serialize_write(db)
        now = utc_now()
        timestamp = stamp(now)
        thread = (
            active_thread(db, session_id, str(request.thread_id), timestamp)
            if request.thread_id
            else None
        )
        if replay := find_replay(db, session_id, request, thread, timestamp):
            return replay
        if (thread and thread.version != plan.version) or epoch(
            db
        ) != plan.snapshot.epoch:
            return None
        if image_id := plan.state.get("image_id"):
            try:
                image = get_image(db, session_id, image_id, now)
            except AppError as exc:
                if request.image_id or exc.status != 404:
                    raise
                return None
            if image.version != plan.state["image_version"]:
                return None
        purge_threads(db, timestamp)
        if thread is None:
            thread = AskThread(
                id=plan.thread_id,
                session_id=session_id,
                initial_client_turn_id=str(request.client_turn_id)
                if request.client_turn_id
                else None,
                version=0,
                state={},
                expires_at=timestamp,
            )
            db.add(thread)
            db.flush()
        thread.version += 1
        thread.state = plan.state
        thread.expires_at = stamp(now + THREAD_TTL)
        turn = AskTurn(
            id=str(uuid4()),
            thread_id=thread.id,
            turn_no=thread.version,
            client_turn_id=str(request.client_turn_id)
            if request.client_turn_id
            else None,
            request_hash=request_hash(request),
            request=request_data(request),
            prior=plan.prior,
            recipe={"blocks": blocks, "mode": mode},
            kb_epoch=plan.snapshot.epoch,
            as_of=plan.snapshot.as_of,
        )
        db.add(turn)
        if thread.version > TURN_LIMIT:
            db.execute(
                delete(AskTurn).where(
                    AskTurn.thread_id == thread.id,
                    AskTurn.turn_no <= thread.version - TURN_LIMIT,
                    AskTurn.client_turn_id.is_(None),
                )
            )
        response = answer_payload(turn, blocks, mode)
        db.commit()
        return response


def read_thread(engine: Engine, session_id: str, thread_id: str) -> dict:
    with Session(engine) as db:
        begin_read(db)
        thread = active_thread(db, session_id, thread_id, stamp(utc_now()))
        turns = list(
            db.scalars(
                select(AskTurn)
                .where(
                    AskTurn.thread_id == thread_id,
                )
                .order_by(AskTurn.turn_no.desc())
                .limit(TURN_LIMIT)
            )
        )
        return {
            "thread_id": thread.id,
            "expires_at": thread.expires_at,
            "turns": [
                {
                    "turn_id": turn.id,
                    "query": turn.request["query"],
                    "as_of": turn.as_of,
                    "blocks": render_turn(db, turn, session_id),
                }
                for turn in reversed(turns)
            ],
        }


def delete_thread(engine: Engine, session_id: str, thread_id: str) -> None:
    with Session(engine) as db:
        serialize_write(db)
        thread = active_thread(db, session_id, thread_id, stamp(utc_now()))
        db.execute(delete(AskTurn).where(AskTurn.thread_id == thread_id))
        db.delete(thread)
        db.commit()
