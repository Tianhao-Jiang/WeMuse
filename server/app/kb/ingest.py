import argparse
import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import get_args
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.catalog import DATA
from app.db import Base, connect
from app.kb.schemas import SourceKind, parse_record
from app.kb.storage import (
    active_records,
    digest,
    publish,
    relation_error,
    serialize_write,
    source_catalog,
    source_error,
    stage_revision,
    stamp,
    utc_now,
)
from app.kb.tables import EntityRow, IngestRun, RevisionRow, SourceRow

SEED_DIR = DATA / "demo"
logger = logging.getLogger(__name__)
MAX_LINE = 128 * 1024


@dataclass(frozen=True)
class InputRow:
    file: str
    line: int
    document: dict


def ingest(
    db: Session,
    paths: list[Path],
    *,
    kind: str | None = None,
    approve: bool = False,
    dry_run: bool = False,
    skip_errors: bool = False,
) -> dict:
    inputs: dict[str, InputRow] = {}
    report = {
        "input_rows": 0,
        "normalized": 0,
        "new": 0,
        "reused": 0,
        "queued": 0,
        "skipped": 0,
        "errors": [],
        "batch_id": None,
    }
    manifest_hash = hashlib.sha256()

    def error(file: str, line: int, code: str, path: str = "") -> None:
        report["errors"].append(
            {"file": file, "line": line, "code": code, "path": path}
        )
        report["skipped"] += 1

    for path in paths:
        try:
            with path.open("rb") as stream:
                for lineno, raw in enumerate(stream, 1):
                    manifest_hash.update(raw)
                    if not raw.strip():
                        continue
                    report["input_rows"] += 1
                    if len(raw.rstrip(b"\r\n")) > MAX_LINE:
                        error(path.name, lineno, "line_too_long")
                        continue
                    try:
                        record = parse_record(raw).model_dump(mode="json")
                    except ValidationError as exc:
                        issue = exc.errors(include_input=False)[0]
                        error(
                            path.name,
                            lineno,
                            issue["type"],
                            "/".join(map(str, issue["loc"])),
                        )
                        continue
                    except (ValueError, RecursionError) as exc:
                        detail = str(exc)
                        prefix, _, field_path = detail.partition(": ")
                        evidence_error = prefix in {
                            "missing eligible evidence",
                            "invalid or duplicate evidence path",
                        }
                        error(
                            path.name,
                            lineno,
                            "invalid_evidence" if evidence_error else "invalid_record",
                            field_path if evidence_error else "",
                        )
                        continue
                    key = record["id"]
                    if key in inputs:
                        error(path.name, lineno, "duplicate_id", "/id")
                    else:
                        inputs[key] = InputRow(path.name, lineno, record)
        except OSError:
            error(path.name, 0, "cannot_read_file")

    sources = source_catalog(db)
    urls = {source["url"]: key for key, source in sources.items()}
    source_ids: dict[str, str] = {}
    new_sources = {}
    business = {}
    for key, row in inputs.items():
        record = row.document
        if record["type"] != "sources":
            business[key] = record
            continue
        data = record["data"]
        if kind and data["kind"] != kind:
            error(row.file, row.line, "wrong_source_kind", "/data/kind")
            continue
        if key in sources and data["url"] != sources[key]["url"]:
            error(row.file, row.line, "source_url_changed", "/data/url")
            continue
        canonical = urls.setdefault(data["url"], key)
        source_ids[key] = canonical
        if canonical not in sources:
            family = data["origin_key"] or data["content_sha256"] or digest(data["url"])
            new_sources[key] = data, family
            sources[key] = {**data, "withdrawn": False, "family_key": family}

    for record in business.values():
        record["source_id"] = source_ids.get(record["source_id"], record["source_id"])
        data = record["data"]
        if data.get("image_source_id"):
            data["image_source_id"] = source_ids.get(
                data["image_source_id"], data["image_source_id"]
            )
        for evidence in data["evidence"]:
            evidence["source_id"] = source_ids.get(
                evidence["source_id"], evidence["source_id"]
            )
        data["evidence"].sort(key=lambda e: (e["path"], e["source_id"]))

    active = active_records(db)
    pending = (
        {}
        if approve
        else {
            key: row
            for key, row in db.execute(
                select(RevisionRow.entity_id, RevisionRow.raw_payload)
                .where(RevisionRow.status == "pending_review")
                .order_by(RevisionRow.created_at, RevisionRow.id)
            )
        }
    )
    while True:
        bad = {}
        known = pending | active | business
        for key, record in business.items():
            evidence = [(e["path"], e["source_id"]) for e in record["data"]["evidence"]]
            if len(evidence) != len(set(evidence)):
                bad[key] = "duplicate_canonical_evidence"
                continue
            problem = source_error(
                record, sources, publishing=approve
            ) or relation_error(record, known)
            if problem:
                bad[key] = problem
        if approve:
            for key, record in active.items():
                if key in business or not (problem := relation_error(record, known)):
                    continue
                data = record["data"]
                for changed in (data.get("event_id"), data.get("parent_event_id")):
                    if changed in business:
                        bad[changed] = problem
        if not bad:
            break
        for key, problem in bad.items():
            row = inputs[key]
            error(row.file, row.line, problem)
            del business[key]

    report["normalized"] = len(source_ids) + len(business)
    if (
        dry_run
        or (report["errors"] and not skip_errors)
        or not (source_ids or business)
    ):
        return report

    batch, now = str(uuid4()), stamp(utc_now())
    batch_row = IngestRun(
        id=batch,
        kind=kind or "seed",
        manifest_name=",".join(p.name for p in paths),
        input_sha256=manifest_hash.hexdigest(),
        created_at=now,
        counts={},
    )
    db.add(batch_row)
    db.add_all(
        [
            SourceRow(id=key, url=data["url"], payload=data, family_key=family)
            for key, (data, family) in new_sources.items()
        ]
    )
    db.flush()
    report["new"] = len(new_sources)
    report["reused"] = len(source_ids) - len(new_sources)
    staged = []
    for record in business.values():
        revision, created = stage_revision(db, record, batch, now)
        report["new" if created else "reused"] += 1
        if revision.status == "pending_review":
            staged.append(revision)
    report["queued"] = len(staged)
    if approve:
        publish(db, staged, reviewer="ingest", now=now)
        report["queued"] = 0
    report["batch_id"] = batch
    batch_row.counts = report
    return report


def seed(db: Session) -> None:
    paths = sorted(SEED_DIR.glob("*.jsonl"))
    if not paths:
        return
    serialize_write(db)
    if db.scalar(
        select(EntityRow.id).where(EntityRow.active_revision_id.is_not(None)).limit(1)
    ):
        return
    report = ingest(db, paths, approve=True, skip_errors=True)
    db.commit()
    for issue in report["errors"]:
        logger.warning(
            "KB seed %s:%s %s %s",
            issue["file"],
            issue["line"],
            issue["code"],
            issue["path"],
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and stage a KB JSONL batch.")
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--kind", choices=get_args(SourceKind), required=True)
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--on-error", choices=("abort", "skip"), default="abort")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    engine = connect()
    if args.dry_run:
        filename = engine.url.database
        missing_sqlite_file = engine.dialect.name == "sqlite" and (
            not filename or filename == ":memory:" or not Path(filename).is_file()
        )
        if missing_sqlite_file or not inspect(engine).has_table("kb_entities"):
            engine.dispose()
            engine = connect("sqlite:///:memory:")
            Base.metadata.create_all(engine)
    else:
        Base.metadata.create_all(engine)
    with Session(engine) as db:
        if not args.dry_run:
            serialize_write(db)
        report = ingest(
            db,
            args.files,
            kind=args.kind,
            approve=args.approve,
            dry_run=args.dry_run,
            skip_errors=args.on_error == "skip",
        )
        db.commit()
    output = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    print(output)
    return int(bool(report["errors"]) and args.on_error == "abort")


if __name__ == "__main__":
    raise SystemExit(main())
