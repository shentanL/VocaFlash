# -*- coding: utf-8 -*-
"""语法学习教程 API（浙江专升本考纲全覆盖 + ADHD 知识卡片结构化 + 随堂练习）。

借鉴 British Council / LetMeEnglish：
- 每篇教程配 3-5 道随堂练习（选择题/填空，即时反馈 + 解析 + 口诀提示）
- CEFR 分级（A1-A2 打基础 → B1 提分 → B2 冲高分），目录可按级筛选
"""
import json
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..core.tutorial import build_lesson, build_structured_lesson, lesson_stats

router = APIRouter(prefix="/api/grammar/tutorials", tags=["tutorials"])

_DATA = Path(__file__).resolve().parent.parent / "data" / "grammar_tutorials.json"
_EX_DATA = Path(__file__).resolve().parent.parent / "data" / "grammar_tutorial_exercises.json"
_LONG_DATA = Path(__file__).resolve().parent.parent / "data" / "long_sentences.json"
_DYN_DATA = Path(__file__).resolve().parent.parent / "data" / "gramviz_dyn.json"
_OBS_DATA = Path(__file__).resolve().parent.parent / "data" / "tutorial_obsidian_notes.json"


def _obsidian_links(tutorial_id: int) -> list[dict]:
    """教程 → Obsidian 笔记链接（obsidian://open?...），映射可由数据文件维护。"""
    if not _OBS_DATA.exists():
        return []
    try:
        cfg = json.loads(_OBS_DATA.read_text(encoding="utf-8"))
    except Exception:
        return []
    names = (cfg.get("mapping") or {}).get(str(tutorial_id)) or []
    vault = str(cfg.get("vault") or "学无止境")
    base = str(cfg.get("notes_dir") or "专升本英语").strip("/")
    out = []
    for name in names:
        rel = f"{base}/{name}"
        uri = ("obsidian://open?vault=" + quote(vault, safe="")
               + "&file=" + quote(rel, safe=""))
        out.append({"name": name, "path": rel + ".md", "uri": uri})
    return out


def _tutorials() -> dict:
    return json.loads(_DATA.read_text(encoding="utf-8"))


def _exercises() -> dict:
    return json.loads(_EX_DATA.read_text(encoding="utf-8"))


def _brief(t) -> dict:
    """目录用的精简字段。"""
    return {"id": t["id"], "title": t["title"], "category": t["category"],
            "level": t.get("level", ""), "cefr": t.get("cefr", ""),
            "est_minutes": t.get("est_minutes", 5),
            "tags": t.get("tags", []),
            "exercise_count": len([e for e in _exercises()["exercises"] if e["tutorial_id"] == t["id"]]),
            "char_count": len(t.get("content", "")),
            "obsidian_notes": _obsidian_links(t["id"])}


@router.get("")
def list_tutorials():
    data = _tutorials()
    return {"tutorials": [_brief(t) for t in data["tutorials"]]}


@router.get("/{tutorial_id}")
def get_tutorial(tutorial_id: int):
    data = _tutorials()
    item = next((t for t in data["tutorials"] if t["id"] == tutorial_id), None)
    if item is None:
        raise HTTPException(404, f"教程不存在: {tutorial_id}")
    out = dict(item)
    out["exercise_count"] = len([e for e in _exercises()["exercises"] if e["tutorial_id"] == tutorial_id])
    out["obsidian_notes"] = _obsidian_links(tutorial_id)
    return out


@router.get("/{tutorial_id}/lesson")
def get_lesson(tutorial_id: int):
    """教程 → ADHD 知识卡片流（节标题/例句/讲解，例句可点听）。

    gramviz: 注入 dyn 动态演示卡(规则动起来)。
    """
    data = _tutorials()
    item = next((t for t in data["tutorials"] if t["id"] == tutorial_id), None)
    if item is None:
        raise HTTPException(404, f"教程不存在: {tutorial_id}")
    # 结构化教程（v2）优先：公式/高亮例句/考点/坑/常见错误；旧文本兜底
    dyn_data = json.loads(_DYN_DATA.read_text(encoding="utf-8")) if _DYN_DATA.exists() else None
    cards = build_structured_lesson(item, dyn_data) if item.get("teach") or item.get("sections") else build_lesson(item["content"])
    ex_count = len([e for e in _exercises()["exercises"] if e["tutorial_id"] == tutorial_id])
    return {"id": item["id"], "title": item["title"], "category": item["category"],
            "level": item.get("level", ""), "cefr": item.get("cefr", ""),
            "est_minutes": item.get("est_minutes", 5),
            "tags": item.get("tags", []), "exercise_count": ex_count,
            "obsidian_notes": _obsidian_links(tutorial_id),
            "formula": item.get("formula", ""),
            "cards": cards, "stats": lesson_stats(cards)}


@router.get("/{tutorial_id}/exercises")
def get_exercises(tutorial_id: int):
    """随堂练习：LetMeEnglish 式填空 + British Council 式选择，附解析/口诀/关联考点。"""
    data = _tutorials()
    item = next((t for t in data["tutorials"] if t["id"] == tutorial_id), None)
    if item is None:
        raise HTTPException(404, f"教程不存在: {tutorial_id}")
    pool = [e for e in _exercises()["exercises"] if e["tutorial_id"] == tutorial_id]
    pool.sort(key=lambda e: e.get("no", 0))
    link = next((e.get("link_category") for e in pool if e.get("link_category")), None)
    return {"tutorial_id": tutorial_id, "title": item["title"],
            "category": item.get("category", ""), "cefr": item.get("cefr", ""),
            "link_category": link, "total": len(pool), "exercises": pool}


class ExRecordItem(BaseModel):
    q_idx: int
    picked: str = ""
    correct: bool = False
    answer: str = ""
    explanation: str = ""


class ExRecordBody(BaseModel):
    records: list[ExRecordItem] = []
    score: int = 0
    total: int = 0
    best_streak: int = 0


class FollowRecordItem(BaseModel):
    card_idx: int
    picked: str = ""
    correct: bool = False
    answer: str = ""
    explanation: str = ""


class FollowRecordBody(BaseModel):
    records: list[FollowRecordItem] = []
    total: int = 0


@router.post("/{tutorial_id}/exercises/records")
def save_exercise_records(tutorial_id: int, body: ExRecordBody, request: Request):
    """永久保存教程随堂练习记录（焊死：已完成的教程拒绝覆盖/重做）。"""
    db = request.app.state.db
    ok = db.save_tutorial_ex(tutorial_id, body.score, body.total, body.best_streak,
                             [r.dict() for r in body.records])
    if not ok:
        raise HTTPException(409, "该教程练习已完成并锁定，不能修改或重做")
    return {"ok": True, "locked": True}


@router.get("/{tutorial_id}/exercises/records")
def get_exercise_records(tutorial_id: int, request: Request):
    """读取教程随堂练习的做题痕迹（答案 + 解析）。"""
    db = request.app.state.db
    done = db.tutorial_ex_done(tutorial_id)
    if done is None:
        return {"done": False, "records": []}
    return {"done": True, **done, "records": db.tutorial_ex_records(tutorial_id)}


@router.post("/{tutorial_id}/follow-records")
def save_follow_records(tutorial_id: int, body: FollowRecordBody, request: Request):
    """永久保存教程跟做记录（焊死：已完成的教程拒绝覆盖/重做）。"""
    db = request.app.state.db
    ok = db.save_tutorial_follow(tutorial_id, body.total,
                                 [r.dict() for r in body.records])
    if not ok:
        raise HTTPException(409, "该教程跟做已完成并锁定，不能修改或重做")
    return {"ok": True, "locked": True}


@router.get("/{tutorial_id}/follow-records")
def get_follow_records(tutorial_id: int, request: Request):
    """读取教程跟做的做题痕迹（答案 + 解析）。"""
    db = request.app.state.db
    done = db.tutorial_follow_done(tutorial_id)
    if done is None:
        return {"done": False, "records": []}
    return {"done": True, **done, "records": db.tutorial_follow_records(tutorial_id)}


ls_router = APIRouter(prefix="/api/grammar", tags=["long-sentences"])


@ls_router.get("/long-sentences")
def long_sentences():
    """刘晓燕式长难句拆解：真题风格长句 → 主干/从句/考点逐层拆。"""
    import json as _json
    data = _json.loads(_LONG_DATA.read_text(encoding="utf-8"))
    return {"sentences": data.get("sentences", [])}


_REF_DATA = Path(__file__).resolve().parent.parent / "data" / "grammar_reference.json"


def _reference() -> dict:
    return json.loads(_REF_DATA.read_text(encoding="utf-8"))


@ls_router.get("/reference")
def grammar_reference():
    """?????British Council Grammar Reference ???????? + ???? + ?????"""
    return _reference()


@ls_router.get("/reference/daily")
def grammar_reference_daily():
    """????????????????????????ADHD ????"""
    import hashlib
    from datetime import date
    data = _reference()
    items = data.get("items", [])
    if not items:
        return {"item": None}
    day = str(date.today())
    idx = int(hashlib.md5(day.encode("utf-8")).hexdigest(), 16) % len(items)
    return {"item": items[idx], "date": day}


# ---------- 教程进度上云（2026-11-25） ----------
@router.get("/progress/all")
def progress_all(request: Request):
    """教程进度的云端副本：完成标记 / 速览偏好 / 随堂练习最好成绩。"""
    return {"items": request.app.state.db.tutorial_progress_all()}


@router.post("/progress/set")
def progress_set(body: dict = None, request: Request = None):
    if not body or not body.get("tutorial_id"):
        raise HTTPException(400, "缺少 tutorial_id")
    return request.app.state.db.tutorial_progress_set(
        int(body["tutorial_id"]), done=body.get("done"), speed=body.get("speed"),
        ex_best=body.get("ex_best"), ex_total=body.get("ex_total"))
