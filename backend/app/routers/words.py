# -*- coding: utf-8 -*-
"""题目生词 API：查词 / 收藏 / 生词本 / 真题考频 / 套题生词提取。"""
import logging
import threading
import time
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core import word_tools

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/words", tags=["words"])

_freq_lock = threading.Lock()
_freq_done = False


def _ensure_exam_freq(db) -> None:
    """\u771f\u9898\u8003\u9891\u53ea\u7b97\u4e00\u6b21\uff1a\u5df2\u6709\u8003\u9891\u5c31\u8df3\u8fc7\uff0c\u5426\u5219\u540e\u53f0\u7b97\uff08\u4e0d\u963b\u585e\u8bf7\u6c42\uff09\u3002"""
    global _freq_done
    if _freq_done:
        return
    with _freq_lock:
        if _freq_done:
            return
        try:
            rows = db._query("SELECT MAX(exam_freq) FROM words")
            if rows and (rows[0][0] or 0) > 0:
                _freq_done = True
                return
        except Exception:
            logger.debug("考频预热检查异常(将后台重算)", exc_info=True)

        def _run():
            global _freq_done
            try:
                fm = word_tools.exam_freq_map(db)
                if fm:
                    db.set_exam_freqs(fm, reset=True)
            except Exception:
                # 后台写库失败 = 考频缺失 → 留痕(可后台重算)
                logger.warning("真题考频写库失败", exc_info=True)
            _freq_done = True

        threading.Thread(target=_run, daemon=True).start()


def _db(request: Request):
    return request.app.state.db


class CollectBody(BaseModel):
    word: str
    sentence: str = ""
    source: str = ""


class ExtractBody(BaseModel):
    texts: list[str] = Field(default_factory=list, max_length=5000)
    deck_key: str = ""
    limit: int | None = Field(default=None, ge=1, le=200)


@router.get("/lookup")
def word_lookup(request: Request, word: str = ""):
    """\u67e5\u8bcd\uff1a\u8bcd\u5e93\u4f18\u5148 + \u751f\u8bcd\u672c\u515c\u5e95 + \u8f7b\u91cf\u515c\u5e95\u8bcd\u5178\u3002"""
    db = _db(request)
    _ensure_exam_freq(db)
    w = (word or "").strip()
    if not w:
        raise HTTPException(400, "\u7f3a\u5c11\u5355\u8bcd")
    info = db.word_lookup(w)
    if info is None:
        meaning = word_tools.fallback_meaning(w)
        if meaning:
            info = {"word": w, "phonetic": "", "meaning": meaning, "example": "",
                    "example_cn": "", "exam_freq": 0, "in_library": False, "word_id": None}
    if info is None:
        return {"word": w, "phonetic": "", "meaning": "", "example": "",
                "example_cn": "", "exam_freq": 0, "in_library": False,
                "collected": False, "found": False}
    # 是否在生词本（复习队列/待学队列/vocab_notes；F7 不再用「有状态」冒充已收藏）
    collected = False
    if info.get("in_library") and info.get("word_id"):
        collected = db.is_notebook_word(info.get("word") or w)
    elif not info.get("in_library"):
        collected = db.is_notebook_word(info.get("word") or w)
    info["collected"] = collected
    info["found"] = True
    # 常考搭配(2026-09): 真题词组 + 常用搭配
    try:
        from ..core.word_collocations import get as coll_get
        info["phrases"] = coll_get(info.get("word") or w)[:8]
    except Exception:
        info["phrases"] = []
    # 名词可数性 + 兼类(2026-09)
    from ..core.countability import countability
    from ..core.plurals import plural
    from ..core.multiclass import multiclass
    info["countability"] = countability(info.get("word") or w)
    info["plural"] = plural(info.get("word") or w)
    info["multiclass"] = multiclass(info.get("word") or w)
    return info


@router.post("/collect")
def word_collect(body: CollectBody, request: Request):
    """\u6536\u85cf\u751f\u8bcd\uff1a\u8bcd\u5e93\u5185\u2192\u590d\u4e60\u961f\u5217\uff0c\u8bcd\u5e93\u5916\u2192\u751f\u8bcd\u672c\u3002"""
    db = _db(request)
    _ensure_exam_freq(db)
    try:
        res = db.collect_word(body.word, body.sentence, body.source)
        _invalidate_collected(db)
        return res
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/extract")
def word_extract(body: ExtractBody, request: Request):
    """\u5957\u9898\u751f\u8bcd\u6e05\u5355\uff1a\u63d0\u53d6\u9898\u76ee\u6587\u672c\u91cc\u4f60\u8fd8\u4e0d\u8ba4\u8bc6\u7684\u8bcd\uff0c\u6309\u9891\u6b21\u6392\u5e8f\u3002"""
    db = _db(request)
    _ensure_exam_freq(db)
    deck_key = (body.deck_key or "").strip()
    deck_id = db._deck_id(deck_key) if deck_key else None
    learned_extra = set()
    if deck_id is not None:
        try:
            rows = db._query(
                "SELECT LOWER(w.word) FROM review_state r JOIN words w ON w.id=r.word_id"
                " WHERE w.deck_id=?", (deck_id,))
            learned_extra = {r[0] for r in rows}
        except Exception:
            logger.debug("已学词读取失败,生词提取不含已学过滤", exc_info=True)
    res = word_tools.extract_unknown_full(
        db, body.texts or [], learned_extra=learned_extra,
        limit=body.limit or 40,
    )
    res["total"] = len(res["words"])
    return res


_COLLECTED_CACHE: dict[str, tuple[float, list[dict]]] = {}
_COLLECTED_TTL = 15.0


def _invalidate_collected(db) -> None:
    _COLLECTED_CACHE.pop(str(getattr(db, "db_path", id(db))), None)


def _collected_all_cached(db) -> list[dict]:
    """生词本全量缓存（15s）：避免每次只取 1 条也重查/重排 2600+ 行。"""
    key = str(getattr(db, "db_path", id(db)))
    now = time.monotonic()
    ent = _COLLECTED_CACHE.get(key)
    if ent and now - ent[0] < _COLLECTED_TTL:
        return ent[1]
    items, _ = db.collected_words(limit=100000, offset=0, q="")
    _COLLECTED_CACHE[key] = (now, items)
    return items


@router.get("/collected")
def words_collected(request: Request, limit: int = 20, offset: int = 0, q: str = ""):
    """生词本（词库内复习队列 + 词库外收藏合并），供词库浏览页展示。"""
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    if not q:
        all_items = _collected_all_cached(_db(request))
        words, total = all_items[offset:offset + limit], len(all_items)
    else:
        words, total = _db(request).collected_words(limit=limit, offset=offset, q=q)
    from ..core.multiclass import multiclass
    from ..core.countability import countability
    from ..core.plurals import plural
    for w in words:                                 # 兼类/可数性/复数(2026-09, 与浏览列表同口径)
        w["multiclass"] = multiclass(w.get("word", ""))
        w["countability"] = countability(w.get("word", ""))
        w["plural"] = plural(w.get("word", ""))
    return {"deck_key": "collected", "total": total, "offset": offset,
            "limit": limit, "words": words}


@router.delete("/collected/{word}")
def words_collected_delete(word: str, request: Request):
    """移出生词本：复习队列 + 生词本同时移除。"""
    db = _db(request)
    if not db.delete_collected(word):
        raise HTTPException(404, f"生词不存在: {word}")
    _invalidate_collected(db)
    return {"deleted": True, "word": word}


@router.get("/notes")
def word_notes(request: Request, limit: int = 300):
    """\u751f\u8bcd\u672c\uff08\u8d85\u7eb2\u8bcd\u6536\u85cf\uff09\u3002"""
    return {"words": _db(request).note_words(limit=min(limit, 500))}


@router.get("/exam-freq")
def exam_freq(request: Request, deck_key: str = "", limit: int = 50):
    """\u67d0\u8bcd\u5e93\u91cc\u771f\u9898\u51fa\u73b0\u8fc7\u7684\u8bcd\uff08\u8003\u9891\u6392\u5e8f\uff09\u3002"""
    db = _db(request)
    _ensure_exam_freq(db)
    deck_id = db._deck_id(deck_key) if deck_key else None
    if deck_id is None:
        return {"words": []}
    return {"words": db.words_with_exam_freq(deck_id, limit=min(limit, 200))}
