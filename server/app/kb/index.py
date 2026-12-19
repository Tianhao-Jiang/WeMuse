import logging
from collections import defaultdict

from sqlalchemy import delete, insert, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.kb.projection import Snapshot, aliases, citation_ids
from app.kb.tables import ChunkRow, EmbeddingRow, ShortTermRow
from app.kb.taxonomy import normalize, shape_label
from app.kb.views import Views

logger = logging.getLogger(__name__)
FTS = "kb_chunks_fts"


def setup_fts(db: Session) -> bool:
    if db.get_bind().dialect.name != "sqlite":
        return False
    try:
        db.execute(
            text(
                "CREATE VIRTUAL TABLE IF NOT EXISTS kb_chunks_fts USING fts5("
                "title, aliases_text, body, content='kb_chunks', "
                "content_rowid='row_id', tokenize='trigram')"
            )
        )
    except OperationalError as exc:
        if "no such module" not in str(exc) and "no such tokenizer" not in str(exc):
            raise
        logger.warning("KB lexical search is using the substring fallback")
        return False
    return True


def chunk_data(
    s: Snapshot, v: Views, key: str
) -> tuple[str, str, str, str | None, list[str]]:
    data = s.records[key]
    identity = s.fact(key, "/identity")
    title = data.get("name") or data["title"]
    alternate = aliases(data)
    body = []
    observed = None
    refs = identity["citation_ids"]
    if s.fact(key, "/name_zh"):
        alternate.append(data["name_zh"])
        refs += s.fact(key, "/name_zh")["citation_ids"]
    if key.startswith("look:"):
        look = v.looks[key]
        observed = look["date"]
        refs = look["citation_ids"]
        body.extend(x for x in (look["person_label"], look["event_label"]) if x)
        for item in v.look_items[key]:
            body.extend(
                filter(
                    None,
                    [
                        shape_label(item["category"], item["subcategory"]),
                        item["color"],
                        item["material"],
                        item["silhouette"],
                        item["brand"]["label"] if item["brand"] else None,
                        *item["details"],
                    ],
                )
            )
    elif key.startswith("event:"):
        event = v.event(key)
        observed = event["date_start"]
        refs = citation_ids(event)
        body.extend(x for x in (event["city"], event["venue"]) if x)
    elif key.startswith("topic:"):
        body.extend([data["summary"], *(row["label"] for row in data["key_items"])])
    elif key.startswith("brand:"):
        body.extend(filter(None, [data["blurb"], *data["search_keywords_cn"]]))
    return title, " ".join(alternate), " ".join(body), observed, refs


def rebuild(db: Session) -> int:
    s = Snapshot(db)
    views = Views(s)
    fts = setup_fts(db)
    for table in (EmbeddingRow, ShortTermRow, ChunkRow):
        db.execute(delete(table))
    chunks, terms = [], []
    for key in s.records:
        if key.startswith("look:") and key not in views.looks:
            continue
        row_id = len(chunks) + 1
        title, alternate, body, observed, refs = chunk_data(s, views, key)
        fields = tuple(map(normalize, (title, alternate, body)))
        chunks.append(
            {
                "row_id": row_id,
                "entity_id": key,
                "title": fields[0],
                "aliases_text": fields[1],
                "body": fields[2],
                "grade": s.fact(key, "/identity")["grade"],
                "observed_on": observed,
                "external": bool(refs) and set(refs) <= s.external,
            }
        )
        masks: dict[str, int] = defaultdict(int)
        for value, bit in zip(fields, (4, 2, 1), strict=True):
            for word in value.split():
                for index in range(len(word) - 1):
                    masks[word[index : index + 2]] |= bit
        terms.extend(
            {"term": term, "row_id": row_id, "field_mask": mask}
            for term, mask in masks.items()
        )
    if chunks:
        db.execute(insert(ChunkRow), chunks)
    if terms:
        db.execute(insert(ShortTermRow), terms)
    if fts:
        db.execute(text("INSERT INTO kb_chunks_fts(kb_chunks_fts) VALUES('rebuild')"))
        db.execute(
            text(
                "INSERT INTO kb_chunks_fts(kb_chunks_fts, rank) VALUES('integrity-check', 1)"
            )
        )
    return len(chunks)
