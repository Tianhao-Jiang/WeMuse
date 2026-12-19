from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class SourceRow(Base):
    __tablename__ = "kb_sources"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    url: Mapped[str] = mapped_column(String(2048), unique=True)
    payload: Mapped[dict] = mapped_column(JSON)
    family_key: Mapped[str]
    takedown_at: Mapped[str | None]
    takedown_reason: Mapped[str | None]
    takedown_by: Mapped[str | None]


class EntityRow(Base):
    __tablename__ = "kb_entities"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    kind: Mapped[str] = mapped_column(index=True)
    active_revision_id: Mapped[str | None] = mapped_column(
        ForeignKey("kb_revisions.id", name="fk_kb_entity_revision", use_alter=True)
    )


class IngestRun(Base):
    __tablename__ = "kb_ingest_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    kind: Mapped[str]
    input_sha256: Mapped[str]
    manifest_name: Mapped[str]
    created_at: Mapped[str]
    counts: Mapped[dict] = mapped_column(JSON)


class RevisionRow(Base):
    __tablename__ = "kb_revisions"
    __table_args__ = (
        UniqueConstraint("entity_id", "primary_source_id", "content_hash"),
        CheckConstraint("status IN ('pending_review','approved','rejected')"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("kb_entities.id"), index=True)
    primary_source_id: Mapped[str] = mapped_column(ForeignKey("kb_sources.id"))
    raw_payload: Mapped[dict] = mapped_column(JSON)
    content_hash: Mapped[str]
    base_revision_id: Mapped[str | None] = mapped_column(ForeignKey("kb_revisions.id"))
    status: Mapped[str] = mapped_column(index=True)
    ingest_batch_id: Mapped[str] = mapped_column(
        ForeignKey("kb_ingest_runs.id"), index=True
    )
    created_at: Mapped[str]
    reviewed_at: Mapped[str | None]
    reviewer: Mapped[str | None]
    review_note: Mapped[str | None]


class EvidenceRow(Base):
    __tablename__ = "kb_evidence"
    __table_args__ = (UniqueConstraint("revision_id", "path", "source_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    revision_id: Mapped[str] = mapped_column(ForeignKey("kb_revisions.id"), index=True)
    path: Mapped[str]
    source_id: Mapped[str] = mapped_column(ForeignKey("kb_sources.id"), index=True)
    grade: Mapped[str]
    locator: Mapped[str | None]


class KBState(Base):
    __tablename__ = "kb_state"
    __table_args__ = (CheckConstraint("id = 1"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    epoch: Mapped[int]


class ChunkRow(Base):
    __tablename__ = "kb_chunks"

    row_id: Mapped[int] = mapped_column(primary_key=True)
    entity_id: Mapped[str] = mapped_column(ForeignKey("kb_entities.id"), unique=True)
    title: Mapped[str]
    aliases_text: Mapped[str]
    body: Mapped[str]
    grade: Mapped[str]
    observed_on: Mapped[str | None]
    external: Mapped[bool] = mapped_column(Boolean)


class ShortTermRow(Base):
    __tablename__ = "kb_short_terms"

    term: Mapped[str] = mapped_column(primary_key=True)
    row_id: Mapped[int] = mapped_column(
        ForeignKey("kb_chunks.row_id"), primary_key=True
    )
    field_mask: Mapped[int]


class EmbeddingRow(Base):
    __tablename__ = "kb_chunk_embeddings"

    row_id: Mapped[int] = mapped_column(
        ForeignKey("kb_chunks.row_id"), primary_key=True
    )
    embedding_key: Mapped[str] = mapped_column(primary_key=True)
    dimensions: Mapped[int]
    text_hash: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(JSON)


class AskThread(Base):
    __tablename__ = "ask_threads"
    __table_args__ = (UniqueConstraint("session_id", "initial_client_turn_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    initial_client_turn_id: Mapped[str | None] = mapped_column(String(36))
    version: Mapped[int]
    state: Mapped[dict] = mapped_column(JSON)
    expires_at: Mapped[str] = mapped_column(index=True)


class AskTurn(Base):
    __tablename__ = "ask_turns"
    __table_args__ = (
        UniqueConstraint("thread_id", "turn_no"),
        UniqueConstraint("thread_id", "client_turn_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    thread_id: Mapped[str] = mapped_column(ForeignKey("ask_threads.id"), index=True)
    client_turn_id: Mapped[str | None] = mapped_column(String(36))
    turn_no: Mapped[int]
    request_hash: Mapped[str]
    request: Mapped[dict] = mapped_column(JSON)
    prior: Mapped[dict] = mapped_column(JSON)
    recipe: Mapped[dict | list[dict]] = mapped_column(JSON)
    kb_epoch: Mapped[int]
    as_of: Mapped[str]


class ImageRow(Base):
    __tablename__ = "kb_images"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    mode: Mapped[str]
    observations: Mapped[dict] = mapped_column(JSON)
    version: Mapped[int]
    expires_at: Mapped[str] = mapped_column(index=True)
