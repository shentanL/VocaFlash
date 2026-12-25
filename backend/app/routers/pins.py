# -*- coding: utf-8 -*-
"""搜索加入学习队列（learning_pins）API（2026-12 隐藏功能）。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..core import flags

router = APIRouter(prefix="/api/learning", tags=["learning"])


def _db(request: Request):
    return request.app.state.db


def _invalidate_collected(db) -> None:
    try:
        from .words import _invalidate_collected as inv
        inv(db)
    except Exception:
        pass


class PinBody(BaseModel):
    word_id: int = 0
    word: str = ""
    source: str = "search"


@router.post("/pins")
def create_pin(body: PinBody, request: Request):
    """点击搜索结果 → 加入标准学习队列（幂等）。"""
    db = _db(request)
    res = db.pin_word(word_id=body.word_id, word=body.word, source=body.source or "search")
    if res.get("status") != "rejected":
        _invalidate_collected(db)
    return res


@router.get("/pins")
def list_pins(request: Request):
    db = _db(request)
    pins = db.list_pins() if flags.enabled("search_pin", True) else []
    return {"count": len(pins), "pins": pins}


@router.delete("/pins/{pin_id}")
def delete_pin(pin_id: int, request: Request):
    db = _db(request)
    if not db.unpin(pin_id):
        raise HTTPException(404, "队列项不存在或已移出")
    _invalidate_collected(db)
    return {"ok": True, "pin_id": pin_id}
