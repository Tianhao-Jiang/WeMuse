from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import AppError
from app.kb.storage import epoch, stamp, utc_now
from app.kb.tables import EntityRow, EvidenceRow, RevisionRow, SourceRow
from app.kb.taxonomy import GRADES

HREFS = {
    "brand": "brands",
    "person": "people",
    "group": "people",
    "event": "events",
    "look": "outfits",
    "topic": "topics",
}


def aliases(data: dict) -> list[str]:
    return [
        row if isinstance(row, str) else row["value"] for row in data.get("aliases", [])
    ]


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def citation_ids(value: object) -> list[str]:
    if isinstance(value, dict):
        return unique(
            value.get("citation_ids", [])
            + [
                key
                for field, child in value.items()
                if field != "citation_ids"
                for key in citation_ids(child)
            ]
        )
    if isinstance(value, list):
        return unique([key for child in value for key in citation_ids(child)])
    return []


class Snapshot:
    def __init__(self, db: Session, now: datetime | None = None) -> None:
        self.now = now or utc_now()
        self.as_of = stamp(self.now)
        self.epoch = epoch(db)
        self.records: dict[str, dict] = {}
        self.citations: dict[str, dict] = {}
        self.external: set[str] = set()
        self.families: dict[str, str] = {}
        self.declared: dict[str, set[str]] = {}
        self.paths: dict[str, dict[str, list[tuple[str, str]]]] = defaultdict(
            lambda: defaultdict(list)
        )
        rows = db.execute(
            select(EntityRow.id, RevisionRow.raw_payload, EvidenceRow, SourceRow)
            .join(RevisionRow, RevisionRow.id == EntityRow.active_revision_id)
            .join(EvidenceRow, EvidenceRow.revision_id == RevisionRow.id)
            .join(SourceRow, SourceRow.id == EvidenceRow.source_id)
            .where(RevisionRow.status == "approved", SourceRow.takedown_at.is_(None))
            .order_by(EntityRow.id, EvidenceRow.path, EvidenceRow.source_id)
        )
        for key, document, evidence, source in rows:
            meta = source.payload
            if meta["license"] == "permission_pending":
                continue
            if (
                meta["published_at"]
                and datetime.fromisoformat(meta["published_at"]) > self.now
            ):
                continue
            self.records[key] = document["data"]
            if key not in self.declared:
                self.declared[key] = {
                    row["path"] for row in document["data"]["evidence"]
                }
            self.paths[key][evidence.path].append((evidence.grade, evidence.id))
            self.families[evidence.id] = source.family_key
            if meta["allow_external_processing"]:
                self.external.add(evidence.id)
            self.citations[evidence.id] = {
                "id": evidence.id,
                "source_id": source.id,
                "title": meta["title"],
                "platform": meta["platform"],
                "url": source.url,
                "published_at": meta["published_at"],
                "captured_at": meta["captured_at"],
                "grade": evidence.grade,
                "locator": evidence.locator,
                "applies_to": [{"entity_id": key, "path": evidence.path}],
            }
        self.records = {
            key: data
            for key, data in self.records.items()
            if self.paths[key].get("/identity")
        }
        self.records = {
            key: data
            for key, data in self.records.items()
            if not key.startswith("look:") or data["person_id"] in self.records
        }

    def fact(self, key: str, *paths: str, minimum: int = 0) -> dict | None:
        candidates = [
            (grade, cid)
            for path in paths
            for grade, cid in self.paths.get(key, {}).get(path, ())
            if GRADES[grade] >= minimum
        ]
        if not candidates or key not in self.records:
            return None
        return {
            "grade": max((grade for grade, _ in candidates), key=GRADES.__getitem__),
            "citation_ids": unique([cid for _, cid in candidates]),
        }

    def refs(self, key: str) -> dict:
        return {path: self.fact(key, path) for path in self.paths[key]}

    def ref(self, key: str | None) -> dict | None:
        if key not in self.records:
            return None
        data = self.records[key]
        kind = key.split(":")[0]
        return {"id": key, "kind": kind, "label": data.get("name") or data["title"]}

    def get(self, value: str, *kinds: str) -> str:
        options = [value] if ":" in value else [f"{kind}:{value}" for kind in kinds]
        for option in options:
            if option.split(":")[0] in kinds and option in self.records:
                return option
        raise AppError(404, "not_found", "暂无可查看的资料。")

    def of(self, *kinds: str) -> list[str]:
        return [key for key in self.records if key.split(":")[0] in kinds]

    def envelope(self, **values: object) -> dict:
        return {
            "as_of": self.as_of,
            **values,
            "citations": self.resolve(citation_ids(values)),
        }

    def resolve(self, ids: list[str]) -> list[dict]:
        return [self.citations[cid] for cid in unique(ids) if cid in self.citations]

    def visible_fields(
        self, key: str, fields: dict[str, str], *, minimum: int = 0
    ) -> dict:
        data = self.records[key]
        return {
            field: data.get(field) if self.fact(key, path, minimum=minimum) else None
            for field, path in fields.items()
        }
