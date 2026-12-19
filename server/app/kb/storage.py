import hashlib
import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import insert_for
from app.kb.tables import EntityRow, EvidenceRow, KBState, RevisionRow, SourceRow


def utc_now() -> datetime:
    return datetime.now(UTC)


def stamp(value: datetime) -> str:
    return (
        value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")
    )


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def begin_read(db: Session) -> None:
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN"))


def serialize_write(db: Session) -> None:
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    else:
        db.execute(
            insert_for(db, KBState).values(id=1, epoch=0).on_conflict_do_nothing()
        )
        db.execute(select(KBState.id).with_for_update())


def epoch(db: Session) -> int:
    return db.scalar(select(KBState.epoch).where(KBState.id == 1)) or 0


def bump_epoch(db: Session) -> None:
    stmt = insert_for(db, KBState).values(id=1, epoch=1)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["id"], set_={"epoch": KBState.epoch + 1}
        )
    )


def active_records(db: Session) -> dict[str, dict]:
    rows = db.execute(
        select(EntityRow.id, RevisionRow.raw_payload)
        .join(RevisionRow, RevisionRow.id == EntityRow.active_revision_id)
        .where(RevisionRow.status == "approved")
    )
    return {key: document for key, document in rows}


def entity_dependencies(document: dict) -> set[str]:
    data = document["data"]
    return {
        value
        for key in ("person_id", "event_id", "group_id", "parent_event_id")
        if (value := data.get(key))
    }.union(
        data.get("people", []),
        data.get("peers", []),
        data.get("dupe_brands", []),
        data.get("related_brands", []),
        (row["brand_id"] for row in data.get("brand_links", [])),
        (row["brand_id"] for row in data.get("items", []) if row.get("brand_id")),
    )


def relation_error(document: dict, entities: dict[str, dict]) -> str | None:
    key, data = document["id"], document["data"]
    deps = entity_dependencies(document)
    if key in deps:
        return "self_reference"
    if not deps <= entities.keys():
        return "unknown_entity"
    parent_id = data.get("parent_event_id")
    if parent_id:
        parent = entities[parent_id]["data"]
        if data["event_type"] == "tour_stop" and parent["event_type"] != "tour":
            return "invalid_tour_parent"
        if (
            data["date_start"]
            and parent["date_start"]
            and not (
                parent["date_start"]
                <= data["date_start"]
                <= data["date_end"]
                <= parent["date_end"]
            )
        ):
            return "event_outside_parent_dates"
        visited = {key}
        while parent_id:
            if parent_id in visited:
                return "event_cycle"
            visited.add(parent_id)
            parent_id = (
                entities.get(parent_id, {}).get("data", {}).get("parent_event_id")
            )
    if data.get("event_id") and data.get("date"):
        event = entities[data["event_id"]]["data"]
        if (
            event["date_start"]
            and not event["date_start"] <= data["date"] <= event["date_end"]
        ):
            return "look_outside_event_dates"
    return None


def source_error(
    document: dict, sources: dict[str, dict], *, publishing: bool
) -> str | None:
    data = document["data"]
    for evidence in data["evidence"]:
        source = sources.get(evidence["source_id"])
        if source is None:
            return "unknown_source"
        if publishing and (
            source["withdrawn"] or source["license"] == "permission_pending"
        ):
            return "source_unavailable"
    image_source = data.get("image_source_id")
    if image_source:
        if sources.get(image_source, {}).get("license") not in {
            "licensed_media",
            "owned",
        }:
            return "unlicensed_image"
        if not any(
            e["source_id"] == image_source and e["path"] == "/image"
            for e in data["evidence"]
        ):
            return "image_source_missing_evidence"
    return None


def source_catalog(db: Session) -> dict[str, dict]:
    return {
        row.id: {
            **row.payload,
            "withdrawn": bool(row.takedown_at),
            "family_key": row.family_key,
        }
        for row in db.scalars(select(SourceRow))
    }


def stage_revision(
    db: Session, document: dict, batch: str, now: str
) -> tuple[RevisionRow, bool]:
    key = document["id"]
    entity = db.get(EntityRow, key)
    if entity is None:
        entity = EntityRow(id=key, kind=key.split(":")[0], active_revision_id=None)
        db.add(entity)
        db.flush()
    source_id = document["source_id"]
    content_hash = digest(document)
    existing = db.scalar(
        select(RevisionRow).where(
            RevisionRow.entity_id == key,
            RevisionRow.primary_source_id == source_id,
            RevisionRow.content_hash == content_hash,
        )
    )
    if existing:
        return existing, False
    revision = RevisionRow(
        id=str(uuid4()),
        entity_id=key,
        primary_source_id=source_id,
        raw_payload=document,
        content_hash=content_hash,
        base_revision_id=entity.active_revision_id,
        status="pending_review",
        ingest_batch_id=batch,
        created_at=now,
    )
    db.add(revision)
    db.flush()
    db.add_all(
        [
            EvidenceRow(id=str(uuid4()), revision_id=revision.id, **evidence)
            for evidence in document["data"]["evidence"]
        ]
    )
    return revision, True


def publish(db: Session, rows: list[RevisionRow], *, reviewer: str, now: str) -> None:
    from app.kb.index import rebuild

    if not rows:
        return
    active = active_records(db)
    documents = {row.entity_id: row.raw_payload for row in rows}
    if len(documents) != len(rows):
        raise ValueError("select one pending revision per entity")
    all_records = active | documents
    sources = source_catalog(db)
    for row in rows:
        if db.get(EntityRow, row.entity_id).active_revision_id != row.base_revision_id:
            raise ValueError(f"stale_revision: {row.entity_id}")
        if error := source_error(row.raw_payload, sources, publishing=True):
            raise ValueError(f"{error}: {row.entity_id}")
    for key, record in all_records.items():
        if error := relation_error(record, all_records):
            raise ValueError(f"{error}: {key}")
    for row in rows:
        row.status, row.reviewer, row.reviewed_at = "approved", reviewer, now
        db.get(EntityRow, row.entity_id).active_revision_id = row.id
    db.flush()
    bump_epoch(db)
    rebuild(db)
