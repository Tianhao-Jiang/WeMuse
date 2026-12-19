import argparse
import asyncio
import json
import os
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.db import Base, connect
from app.engine import llm
from app.kb.answer import AskRequest, build_answer
from app.kb.assistance import (
    apply_model,
    apply_recommendation,
    model_proposal,
    rewrite_ids,
    rewrite_scene,
)
from app.kb.ingest import ingest, seed
from app.kb.projection import Snapshot, citation_ids
from app.kb.schemas import strict_json
from app.kb.storage import serialize_write
from app.kb.threads import TurnPlan
from app.kb.views import Views

SERVER = Path(__file__).resolve().parents[2]
FIXTURES = SERVER / "tests" / "fixtures" / "kb"
QUESTIONS = SERVER / "eval" / "questions.jsonl"
DEFAULT_AS_OF = datetime(2026, 12, 8, 10, tzinfo=UTC)


def objects(value: object) -> Iterator[dict]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from objects(child)


def scope_blocks(blocks: list[dict], scope: str | None) -> list[dict]:
    if scope in {"exact", "related"}:
        return [block for block in blocks if block.get("match") == scope]
    if scope in {
        "entities",
        "entity",
        "requested_event",
        "parent_event",
        "subject",
        "group",
    }:
        return [
            entry
            for block in blocks
            if block["type"] == "entity_card"
            for entry in block["entities"]
            if scope in {"entities", "entity"} or entry["role"] == scope
        ]
    if scope in {"status", "scope"}:
        scope = "status_note"
    if scope in {None, "any", "all", "answer"}:
        return blocks
    return [block for block in blocks if block["type"] == scope]


def named(value: dict, entity_id: str) -> bool:
    direct_ids = (
        value.get("id"),
        value.get("person_id"),
        value.get("event_id"),
        value.get("look_id"),
        value.get("item_id"),
    )
    return entity_id in direct_ids or any(
        isinstance(value.get(key), dict) and value[key].get("id") == entity_id
        for key in ("entity", "brand", "look", "topic")
    )


def leaves(value: object, path: list[str]) -> list:
    if not path:
        return [value]
    key, *rest = path
    if isinstance(value, dict):
        if key in value:
            return leaves(value[key], rest)
        mirror = {"brand_id": "brand", "date_start": "date_from", "date_end": "date_to"}
        if key == "brand_id" and isinstance(value.get("brand"), dict):
            return leaves(value["brand"]["id"], rest)
        if key in mirror and mirror[key] in value:
            return leaves(value[mirror[key]], rest)
    if isinstance(value, list):
        selected = (
            value
            if key == "*"
            else [
                row
                for row in value
                if isinstance(row, dict)
                and (
                    key in {row.get("key"), row.get("id")}
                    or str(row.get("id", "")).endswith(f"/{key}")
                )
            ]
        )
        if key.isdecimal() and int(key) < len(value):
            selected = [value[int(key)]]
        if selected:
            return [item for row in selected for item in leaves(row, rest)]
        return [item for row in value for item in leaves(row, path)]
    return []


def matches(blocks: list[dict], criterion: dict, value: object) -> bool:
    pool = scope_blocks(blocks, criterion.get("scope"))
    entity_id, path = criterion.get("entity_id"), criterion.get("path")
    candidates = [row for block in pool for row in objects(block)]
    if entity_id:
        candidates = [row for row in candidates if named(row, entity_id)]
    if path is None:
        if value == "ANY_NON_NULL" or value is None:
            return bool(candidates)
        return any(value == row for row in candidates)
    parts = [
        segment.replace("~1", "/").replace("~0", "~") for segment in path.split("/")[1:]
    ]
    actual = [field for row in candidates for field in leaves(row, parts)]
    # Some criteria name the enclosing event and point directly at its outfit's brand.
    if parts in (["brand_id"], ["brand"]):
        actual += [
            child["brand"]["id"] if parts == ["brand_id"] else child["brand"]
            for row in candidates
            for child in objects(row)
            if isinstance(child.get("brand"), dict)
        ]
    if value == "ANY_NON_NULL":
        return any(field is not None for field in actual)
    return any(
        field == value or (isinstance(field, list) and value in field)
        for field in actual
    )


def inspect_brands(blocks: list[dict]) -> tuple[int, int]:
    citations = {
        row["id"]: row
        for block in blocks
        if block["type"] == "citations"
        for row in block["items"]
    }
    tested = unsupported = 0
    for block in blocks:
        if block["type"] != "look_breakdown":
            continue
        actual = set()
        look_id = block["look"]["id"]
        for item in block["items"]:
            if not item["brand"]:
                continue
            tested += 1
            brand_id = item["brand"]["id"]
            brand_ref = item["field_refs"].get("brand", {})
            path = f"/items/{item['id'].rsplit('/', 1)[-1]}/brand_id"
            allowed = any(
                citations.get(cid, {}).get("grade") in {"verified", "reported"}
                and {"entity_id": look_id, "path": path} in citations[cid]["applies_to"]
                for cid in brand_ref.get("citation_ids", ())
            )
            if allowed:
                actual.add(brand_id)
            else:
                unsupported += 1
        card_brands = {brand["id"] for brand in block["look"]["brands"]}
        unsupported += len(card_brands - actual)
        tested += len(card_brands - actual)
    return tested, unsupported


def question_rows(path: Path) -> list[dict]:
    rows = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = strict_json(line)
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise TypeError("expected id")
            AskRequest.model_validate({"query": row.get("query")})
            for key in ("must", "forbid"):
                if not isinstance(row.get(key, []), list) or any(
                    not isinstance(criterion, dict) for criterion in row.get(key, [])
                ):
                    raise ValueError(f"expected {key} criteria")
            if (
                type(row.get("min_citations", 0)) is not int
                or row.get("min_citations", 0) < 0
            ):
                raise ValueError("invalid min_citations")
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"{path.name}:{lineno}: invalid evaluation question"
            ) from exc
        rows.append(row)
    if not rows:
        raise ValueError(f"{path.name}: no questions")
    return rows


async def run_eval(
    db: Session,
    questions: list[dict],
    *,
    as_of: datetime,
    provider: llm.Provider | None = None,
    fixture_dir: Path = FIXTURES,
) -> dict:
    facts_hit = total_facts = brand_claims = unsupported = ref_hits = ref_count = 0
    failures = []
    elapsed = []
    for row in questions:
        started = time.perf_counter()
        request_data = {"query": row["query"], "profile": row.get("profile")}
        turns = [request_data] + [
            {"query": turn} if isinstance(turn, str) else turn
            for turn in row.get("turns", [])
        ]
        state: dict = {}
        blocks = []
        all_turns = []
        observations = None
        if fixture_id := row.get("image_fixture_id"):
            if not isinstance(fixture_id, str) or Path(fixture_id).name != fixture_id:
                raise ValueError(f"{row['id']}: invalid image fixture ID")
            data = strict_json(
                (fixture_dir / f"{fixture_id}.json").read_text(encoding="utf-8")
            )
            observations = data["items"]
        for turn in turns:
            request = AskRequest.model_validate(turn)
            s = Snapshot(db, as_of)
            v = Views(s)
            prior = state
            answer = build_answer(db, v, request, prior, observations=observations)
            blocks, state = answer.blocks, answer.state
            if provider:
                plan = TurnPlan("", 0, prior, answer, s)
                if proposal := await model_proposal(provider, request, plan):
                    model, context = proposal
                    scene = rewrite_scene(model, context)
                    ids = [] if scene else rewrite_ids(model, context)
                    if ids or scene:
                        rewritten = build_answer(
                            db,
                            v,
                            request,
                            prior,
                            observations=observations,
                            rewritten=ids,
                            scene_rewrite=scene,
                        )
                        if rewritten.blocks != blocks or rewritten.state != state:
                            blocks, state = rewritten.blocks, rewritten.state
                            apply_recommendation(
                                TurnPlan("", 0, prior, rewritten, s),
                                blocks,
                                model,
                                context,
                            )
                        else:
                            blocks, _ = apply_model(plan, model, context)
                    else:
                        blocks, _ = apply_model(plan, model, context)
            all_turns.append(blocks)
        issues = []
        for key in ("must", "forbid"):
            for criterion in row.get(key, []):
                turn = criterion.get("turn")
                candidates = all_turns[turn] if type(turn) is int else blocks
                value = criterion.get("expected" if key == "must" else "value")
                found = matches(candidates, criterion, value)
                if key == "must":
                    total_facts += 1
                    facts_hit += int(found)
                    if not found:
                        issues.append({"missing": criterion})
                elif found:
                    issues.append({"forbidden": criterion})
                    if str(criterion.get("path", "")).endswith(("/brand", "/brand_id")):
                        unsupported += 1
                        brand_claims += 1
        for blocks_for_turn in all_turns:
            tested, invalid = inspect_brands(blocks_for_turn)
            brand_claims += tested
            unsupported += invalid
            refs = citation_ids(blocks_for_turn[:-1])
            resolved = {
                c["id"]
                for c in blocks_for_turn[-1]["items"]
                if c["url"] and c["applies_to"]
            }
            ref_hits += sum(cid in resolved for cid in refs)
            ref_count += len(refs)
        if len(blocks[-1]["items"]) < row.get("min_citations", 0):
            issues.append("min_citations")
        if row.get("expected_status") and not any(
            block.get("code") == row["expected_status"] for block in blocks
        ):
            issues.append("expected_status")
        if issues:
            failures.append({"id": row["id"], "issues": issues})
        elapsed.append((time.perf_counter() - started) * 1000)
    ordered = sorted(elapsed)
    return {
        "as_of": as_of.isoformat(),
        "questions": len(questions),
        "facts_hit": facts_hit,
        "expected_facts": total_facts,
        "fact_hit_rate": facts_hit / total_facts if total_facts else None,
        "brand_claims": brand_claims,
        "unsupported_brand_claims": unsupported,
        "brand_hallucination_rate": unsupported / brand_claims if brand_claims else 0.0,
        "citations_resolved": ref_hits,
        "citation_refs": ref_count,
        "citation_resolution_rate": ref_hits / ref_count if ref_count else None,
        "p95_ms": round(ordered[max(0, (95 * len(ordered) + 99) // 100 - 1)], 2),
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate reviewed outfit answers on a frozen date."
    )
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--mode", choices=("rules", "llm_assisted"), default="rules")
    parser.add_argument("--as-of", default=DEFAULT_AS_OF.isoformat())
    args = parser.parse_args()
    path = args.questions or (
        QUESTIONS if QUESTIONS.is_file() else FIXTURES / "questions.jsonl"
    )
    try:
        rows = question_rows(path)
        as_of = datetime.fromisoformat(args.as_of)
        if not as_of.tzinfo:
            as_of = as_of.replace(tzinfo=UTC)
        provider = llm.provider() if args.mode == "llm_assisted" else None
        if args.mode == "llm_assisted" and not provider:
            parser.error(
                "--mode llm_assisted requires a configured WEMUSE_LLM provider"
            )
        fixture = path.resolve() == (FIXTURES / "questions.jsonl").resolve()
        engine = connect(
            None if not fixture and os.getenv("DATABASE_URL") else "sqlite:///:memory:"
        )
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            if fixture:
                serialize_write(db)
                sources = [FIXTURES / "seoul.jsonl", FIXTURES / "editorial.jsonl"]
                report = ingest(db, sources, approve=True)
                if report["errors"]:
                    raise ValueError(f"fixture ingest failed: {report['errors']}")
                db.commit()
            else:
                seed(db)
            result = asyncio.run(
                run_eval(
                    db, rows, as_of=as_of, provider=provider, fixture_dir=path.parent
                )
            )
        engine.dispose()
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(
        json.dumps(
            {"question_set": path.name, "fixture": fixture, **result},
            ensure_ascii=False,
            indent=2,
        )
    )
    return int(
        bool(result["failures"] or result["unsupported_brand_claims"])
        or result["citations_resolved"] != result["citation_refs"]
    )


if __name__ == "__main__":
    raise SystemExit(main())
