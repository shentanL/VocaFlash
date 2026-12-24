# -*- coding: utf-8 -*-
"""句子翻译端点(2026-10): 出题(英译汉/汉译英) + AI 按要点精判。"""
from fastapi import APIRouter, Request
from pydantic import BaseModel

from ..core import translate

router = APIRouter(prefix="/api/translate", tags=["translate"])


class CheckBody(BaseModel):
    sid: int
    mode: str = "en2zh"
    answer: str = ""
    request_id: str = ""      # 前端每次「有意提交」生成；重试必须复用（幂等）


class AnalysisBody(BaseModel):
    log_id: int


@router.get("/session")
def translate_session(request: Request, mode: str = "en2zh"):
    """取 5 句(不重复, 易→难)。"""
    return translate.pick_session(request.app.state.db, mode, n=5)


@router.post("/check")
def translate_check(body: CheckBody, request: Request):
    """AI 判定一句翻译(要点核对 + 意思优先 + 参考译文)。request_id 保证重复/并发提交幂等。"""
    if len(body.answer or "") > 2000:
        return {"error": "译文过长（上限 2000 字符）"}
    return translate.check_translation(request.app.state.db, body.sid, body.mode, body.answer,
                                       request_id=(body.request_id or "").strip()[:64])


@router.get("/meta")
def translate_meta(ids: str = ""):
    """补全旧翻译存档的语法点/笔记目标（只读，不写库）。"""
    parsed = []
    for part in (ids or "").split(",")[:20]:
        try:
            parsed.append(int(part.strip()))
        except ValueError:
            continue
    return {"items": translate.meta_for_ids(parsed)}


@router.get("/stats")
def translate_stats(request: Request):
    return translate.stats(request.app.state.db)


@router.get("/mistakes")
def translate_mistakes(request: Request):
    """错题本: 待重练句(带错因/下次复习日)。"""
    return translate.mistakes(request.app.state.db)


@router.get("/history")
def translate_history(request: Request, limit: int = 100):
    """答题记录: 每次作答一条(倒序, 含解析/参考译文)。"""
    return translate.history(request.app.state.db, limit)


@router.post("/analysis")
def translate_analysis(body: AnalysisBody, request: Request):
    """补生成某条历史记录的详细解析(老记录无解析时现场判定并写回, 不新增记录)。"""
    return translate.fill_analysis(request.app.state.db, body.log_id)
