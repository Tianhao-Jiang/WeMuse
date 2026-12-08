import os
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, Header, Request, Response
from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    Integer,
    String,
    create_engine,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import Insert as PostgresInsert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import Insert as SQLiteInsert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

from app.engine.memory import current_time, read_memory
from app.errors import AppError
from app.models import Look, Memory, StyleCard

VAR = Path(__file__).resolve().parents[1] / "var"


class Base(DeclarativeBase):
    pass


class SessionRow(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[str] = mapped_column(String(40))
    safety_clear: Mapped[bool] = mapped_column(Boolean, default=True)


class LookRow(Base):
    __tablename__ = "looks"

    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), primary_key=True)
    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    rejected: Mapped[list[str]] = mapped_column(JSON)


class InteractionRow(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    look_id: Mapped[str | None] = mapped_column(String(80), index=True)
    type: Mapped[str] = mapped_column(String(24))
    created_at: Mapped[str] = mapped_column(String(40))
    structured: Mapped[bool] = mapped_column(Boolean, default=False)


class MemoryRow(Base):
    __tablename__ = "memories"

    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), primary_key=True)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)


class StyleCardRow(Base):
    __tablename__ = "style_cards"

    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)


def connect(url: str | None = None) -> Engine:
    url = url or os.getenv("DATABASE_URL") or f"sqlite:///{VAR / 'wemuse.db'}"
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database in {None, "", ":memory:"}:
        return create_engine(
            parsed, poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
    return create_engine(parsed, pool_pre_ping=True)


def db_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as db:
        yield db


DB = Annotated[Session, Depends(db_session)]


def insert_for(db: Session, model: type[Base]) -> PostgresInsert | SQLiteInsert:
    return sqlite_insert(model) if db.bind.dialect.name == "sqlite" else pg_insert(model)


def ensure_session(db: Session, session_id: str, now: datetime) -> None:
    if db.get(SessionRow, session_id):
        return
    result = db.execute(
        insert_for(db, SessionRow)
        .values(
            id=session_id,
            created_at=(now - timedelta(days=5)).isoformat(),
            safety_clear=True,
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    if result.rowcount:
        for days_ago, action in ((5, "demo_task"), (3, "demo_task"), (1, "demo_visit")):
            audit(db, session_id, None, action, now - timedelta(days=days_ago))
    db.commit()


def session_key(
    request: Request,
    response: Response,
    db: DB,
    header: Annotated[str | None, Header(alias="X-WeMuse-Session")] = None,
) -> str:
    if header not in {None, "ssr", "ephemeral"}:
        try:
            session_id = str(UUID(header))
        except (ValueError, AttributeError) as exc:
            raise AppError(400, "invalid_session", "会话标识需要是 UUID。") from exc
    else:
        try:
            session_id = str(UUID(request.cookies.get("wemuse_session", "")))
        except ValueError:
            session_id = str(uuid4())
            response.set_cookie("wemuse_session", session_id, httponly=True, samesite="lax")
    ensure_session(db, session_id, current_time())
    return session_id


SessionKey = Annotated[str, Depends(session_key)]


def save_look(
    db: Session, session_id: str, look: Look, rejected: frozenset[str] = frozenset()
) -> None:
    stmt = insert_for(db, LookRow).values(
        session_id=session_id,
        id=look.id,
        payload=look.model_dump(mode="json"),
        rejected=sorted(rejected),
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["session_id", "id"],
            set_={"payload": stmt.excluded.payload, "rejected": stmt.excluded.rejected},
        )
    )


def serialize_edits(db: Session, session_id: str) -> None:
    if db.bind.dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    else:
        db.execute(select(SessionRow).where(SessionRow.id == session_id).with_for_update())


def save_memory(db: Session, session_id: str, memory: Memory) -> None:
    db.add(MemoryRow(session_id=session_id, id=memory.id, payload=memory.model_dump(mode="json")))


def memories_for(db: Session, session_id: str) -> list[Memory]:
    rows = db.scalars(select(MemoryRow).where(MemoryRow.session_id == session_id))
    return sorted(
        (read_memory(row.payload) for row in rows), key=lambda memory: memory.created_at
    )


def card_for(db: Session, session_id: str) -> StyleCard | None:
    row = db.get(StyleCardRow, session_id)
    return StyleCard.model_validate(row.payload) if row else None


def save_card(db: Session, session_id: str, card: StyleCard) -> None:
    stmt = insert_for(db, StyleCardRow).values(
        session_id=session_id, payload=card.model_dump(mode="json")
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["session_id"],
            set_={"payload": stmt.excluded.payload},
        )
    )


def audit(
    db: Session,
    session_id: str,
    look_id: str | None,
    action: str,
    now: datetime,
    *,
    structured: bool = False,
) -> None:
    db.add(
        InteractionRow(
            session_id=session_id,
            look_id=look_id,
            type=action,
            created_at=now.isoformat(),
            structured=structured,
        )
    )
