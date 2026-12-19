from uuid import UUID

from fastapi import APIRouter

from app.db import DB, SessionKey
from app.errors import AppError
from app.kb import taobao, web_lookup
from app.kb.images import get_image
from app.kb.scan_styling import styling
from app.kb.shopping import COLORS, DETAILS, SHAPE_OPTIONS, SearchRequest, search_terms
from app.kb.storage import utc_now

router = APIRouter(prefix="/kb/images")


@router.get("/options")
def options() -> dict:
    return {
        "shapes": [
            {"category": cat, "subcategory": shape, "label": label}
            for cat, shapes in SHAPE_OPTIONS.items()
            for shape, label in shapes.items()
        ],
        "colors": COLORS,
        "web_enabled": web_lookup.enabled(),
        "taobao_enabled": taobao.credentials() is not None,
        "details": DETAILS,
    }


def check_selection(id: UUID, body: SearchRequest, session: SessionKey, db: DB) -> str | None:
    row = get_image(db, session, str(id), utc_now())
    if body.version != row.version:
        raise AppError(409, "image_version_conflict", "识图内容已更新，请重新识别。")
    for item in row.observations["items"]:
        if item["observation_id"] == body.observation_id:
            return item.get("brand_hint") if body.use_brand else None
    raise AppError(422, "invalid_observation", "未找到选择的单品。")


@router.post("/{id}/search")
def find(id: UUID, body: SearchRequest, session: SessionKey, db: DB) -> dict:
    hint = check_selection(id, body, session, db)
    return {"queries": search_terms(body, hint), "products": [], "styling": styling(body)}


@router.post("/{id}/web")
def web(id: UUID, body: SearchRequest, session: SessionKey, db: DB) -> dict:
    hint = check_selection(id, body, session, db)
    if body.budget_cny is not None:
        raise AppError(422, "web_budget_unsupported", "网页线索没有可靠价格，不能按预算筛选。")
    db.close()
    return {"results": web_lookup.lookup(body, hint)}


@router.post("/{id}/taobao")
def marketplace(id: UUID, body: taobao.TaobaoRequest, session: SessionKey, db: DB) -> dict:
    hint = check_selection(id, body, session, db)
    db.close()
    return {"products": taobao.lookup(body, hint)}
