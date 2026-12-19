import argparse
import json

from sqlalchemy.orm import Session

from app.db import Base, connect
from app.kb.index import rebuild
from app.kb.storage import serialize_write


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rebuild the reviewed KB search index."
    )
    parser.add_argument("--embed", action="store_true")
    args = parser.parse_args()
    engine = connect()
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        serialize_write(db)
        chunks = rebuild(db)
        db.commit()
        embedded = 0
        if args.embed:
            from app.kb.embeddings import reindex_embeddings

            embedded = reindex_embeddings(db)
    print(json.dumps({"chunks": chunks, "embeddings": embedded}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
