# -*- coding: utf-8 -*-
"""写作模板 + 翻译技巧 API（浙江专升本英语 Part III 翻译 + Part IV 写作）。
ADHD 化：口诀 + 中英对照句子框架 + 可套用练习（一题一屏即时反馈）。
"""
import json
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/wt", tags=["writing-translation"])

_T = Path(__file__).resolve().parent.parent / "data" / "writing_templates.json"
_S = Path(__file__).resolve().parent.parent / "data" / "translation_skills.json"
_U = Path(__file__).resolve().parent.parent / "data" / "essay_word_upgrades.json"
_SEN = Path(__file__).resolve().parent.parent / "data" / "essay_universal_sentences.json"


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _brief(x: dict, kind: str) -> dict:
    return {"id": x["id"], "kind": kind, "category": x.get("category", ""),
            "name": x["name"], "scenario": x.get("scenario", ""),
            "mnemonic": x.get("mnemonic", ""), "est_minutes": x.get("est_minutes", 5),
            "practice_count": len(x.get("practice", []))}


@router.get("/templates")
def list_templates():
    return {"templates": [_brief(x, "template") for x in _load(_T)["templates"]]}


@router.get("/templates/{template_id}")
def get_template(template_id: int):
    item = next((t for t in _load(_T)["templates"] if t["id"] == template_id), None)
    if item is None:
        raise HTTPException(404, f"作文模板不存在: {template_id}")
    return item


@router.get("/skills")
def list_skills():
    return {"skills": [_brief(x, "skill") for x in _load(_S)["skills"]]}


@router.get("/skills/{skill_id}")
def get_skill(skill_id: int):
    item = next((t for t in _load(_S)["skills"] if t["id"] == skill_id), None)
    if item is None:
        raise HTTPException(404, f"翻译技巧不存在: {skill_id}")
    return item


@router.get("/upgrades")
def word_upgrades(q: str = ""):
    """刘晓燕式单词升级表：作文里的初中词 → 高分词（60 组，可搜索）。"""
    data = _load(_U)
    ups = data.get("upgrades", [])
    if q:
        ql = q.strip().lower()
        ups = [u for u in ups if ql in u.get("common", "").lower() or ql in u.get("advanced", "").lower() or ql in u.get("zh", "")]
    return {"upgrades": ups}


@router.get("/sentences")
def universal_sentences():
    """刘晓燕式万能句型库：开头/主体/结尾/观点/衔接五类高分句型。"""
    data = _load(_SEN)
    return {"sentences": data.get("sentences", [])}


# ---------- 作文批改历史（2026-11-25：落库，可回看） ----------
@router.post("/essay-reviews")
def essay_review_save(body: dict = None, request: Request = None):
    if not body:
        raise HTTPException(400, "缺少内容")
    rid = request.app.state.db.essay_review_add(
        body.get("prompt", ""), body.get("essay", ""),
        body.get("review", ""), body.get("source", ""))
    return {"id": rid}


@router.get("/essay-reviews")
def essay_review_list(request: Request, limit: int = 20):
    return {"items": request.app.state.db.essay_reviews_list(limit)}
