import argparse
import json

from sqlalchemy.orm import Session

from app.db import Base, connect
from app.kb.index import rebuild
from app.kb.storage import bump_epoch, serialize_write, stamp, utc_now
from app.kb.tables import SourceRow


def takedown(db: Session, source_id: str, *, reason: str, actor: str) -> bool:
    row = db.get(SourceRow, source_id)
    if row is None:
        raise ValueError("unknown_source")
    if row.takedown_at:
        return False
    row.takedown_at, row.takedown_reason, row.takedown_by = (
        stamp(utc_now()),
        reason,
        actor,
    )
    db.flush()
    bump_epoch(db)
    rebuild(db)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Withdraw a KB source.")
    parser.add_argument("--source", "--source-id", required=True)
    parser.add_argument("--reason", default="withdrawn")
    parser.add_argument("--actor", default="cli")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    engine = connect()
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        serialize_write(db)
        try:
            changed = takedown(db, args.source, reason=args.reason, actor=args.actor)
        except ValueError as exc:
            parser.exit(1, str(exc) + "\n")
        if not args.dry_run:
            db.commit()
    print(
        json.dumps(
            {"source_id": args.source, "changed": changed, "dry_run": args.dry_run}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
