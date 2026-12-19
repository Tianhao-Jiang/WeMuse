import argparse
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Base, connect
from app.kb.storage import publish, serialize_write, stamp, utc_now
from app.kb.tables import RevisionRow


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List, approve, or reject KB revisions."
    )
    parser.add_argument("action", choices=("list", "approve", "reject"))
    parser.add_argument("--batch")
    parser.add_argument("--entity")
    parser.add_argument("--revision", action="append")
    parser.add_argument("--reviewer", default="cli")
    parser.add_argument("--reason")
    parser.add_argument(
        "--state",
        choices=("pending_review", "approved", "rejected"),
        default="pending_review",
    )
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    filters = (
        (RevisionRow.ingest_batch_id, args.batch),
        (RevisionRow.entity_id, args.entity),
    )
    stmt = select(RevisionRow).where(RevisionRow.status == args.state)
    for column, value in filters:
        if value:
            stmt = stmt.where(column == value)
    if args.revision:
        stmt = stmt.where(RevisionRow.id.in_(args.revision))
    if args.action != "list" and (
        not (args.batch or args.entity or args.revision)
        or args.state != "pending_review"
    ):
        parser.error("select a pending batch, entity, or revision")
    engine = connect()
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if args.action == "list":
            stmt = stmt.limit(max(1, args.limit))
        else:
            serialize_write(db)
        rows = list(db.scalars(stmt.order_by(RevisionRow.created_at, RevisionRow.id)))
        now = stamp(utc_now())
        if args.action == "approve":
            try:
                publish(db, rows, reviewer=args.reviewer, now=now)
            except ValueError as exc:
                parser.exit(1, str(exc) + "\n")
        if args.action == "reject":
            for row in rows:
                row.status = "rejected"
                row.reviewer = args.reviewer
                row.reviewed_at = now
                row.review_note = args.reason
        db.commit()
        print(
            json.dumps(
                [
                    {
                        "id": row.id,
                        "entity_id": row.entity_id,
                        "batch": row.ingest_batch_id,
                        "status": row.status,
                    }
                    for row in rows
                ],
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
