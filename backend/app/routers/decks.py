# -*- coding: utf-8 -*-
"""词库 API：三档词库列表 / 单词分页 / 搜索（词条含音素拆分 + 专升本分层）。"""
import time

from fastapi import APIRouter, HTTPException, Request

from .. import vocab_features
from ..core.phonetics import word_phonemes
from ..core.memory_tools import homophone as mem_homophone, confusable as mem_confusable
from ..core.word_forms import lookup as forms_lookup
from ..core.sentence_roles import roles_for, attach
from ..core.countability import countability
from ..core.plurals import plural
from ..core.multiclass import multiclass

router = APIRouter(prefix="/api", tags=["decks"])

TIER_ORDER = {"core": 0, "advanced": 1, "basic": 2}


def _with_phonemes(items: list[dict]) -> list[dict]:
    for idx, item in enumerate(items):
        item = vocab_features.clean_example(item)  # 美漫台词不污染词库例句
        items[idx] = item
        item["phonemes"] = word_phonemes(item.get("phonetic", ""))
        item["homophone"] = mem_homophone(item.get("word", ""))
        item["confusable"] = mem_confusable(item.get("word", ""))
        item["word_forms"] = forms_lookup(item.get("word", ""))
    return items


@router.get("/decks")
def list_decks(request: Request):
    from ..vocab import VISIBLE_DECKS
    decks = request.app.state.db.list_decks()
    # 临时只展示专升本词库（其余先隐藏；恢复时把 vocab.VISIBLE_DECKS 改为 None）
    if VISIBLE_DECKS:
        decks = [d for d in decks if d["key"] in VISIBLE_DECKS]
    return {"decks": decks}


@router.get("/decks/{deck_key}/candidates")
def candidates_audit(deck_key: str, request: Request,
                     sample: int = 5):
    """候选审计（V2.1）：每个词为什么被排除 / 谁才是新词候选。"""
    db = request.app.state.db
    did = db._deck_id(deck_key)
    if did is None:
        raise HTTPException(404, "词库不存在")
    return db.audit_candidates(did, sample=max(0, min(sample, 20)))


@router.get("/decks/{deck_key}/why")
def why_not_selected(deck_key: str, word: str, request: Request):
    """解释某个词为什么在/不在学习队列（V2.1，只读）。"""
    db = request.app.state.db
    did = db._deck_id(deck_key)
    if did is None:
        raise HTTPException(404, "词库不存在")
    return db.explain_candidate(did, word)


_DECK_WORDS_CACHE: dict[tuple[str, str], tuple[float, list[dict], dict]] = {}


def warm_deck_cache(db) -> None:
    """启动后台预热：首次打开词库不再等全量取词+分层。"""
    try:
        for d in db.list_decks():
            _deck_words_cached(db, d["key"])
    except Exception:
        pass
_DECK_WORDS_TTL = 300.0  # 5 分钟；词库数据变更后重启或过期自动刷新


def _deck_words_cached(db, deck_key: str) -> tuple[list[dict], dict]:
    """按词库缓存全量词 + 分层统计，避免每次请求重查 4000+ 行并重排。"""
    now = time.monotonic()
    cache_key = (str(getattr(db, "db_path", id(db))), deck_key)
    ent = _DECK_WORDS_CACHE.get(cache_key)
    if ent and now - ent[0] < _DECK_WORDS_TTL:
        return ent[1], ent[2]
    words = vocab_features.with_tier(db.query_words(deck_key, limit=100000, offset=0))
    # 词库列表补充原始配图：本词 ID 无图时，回退到同词条在其他词库的已审配图
    rows = db._query("SELECT id, word, COALESCE(image_url, '') FROM words")
    id_img = {r[0]: r[2] for r in rows if r[2]}
    word_img = {}
    for r in rows:
        if r[2]:
            word_img.setdefault((r[1] or "").strip().lower(), r[2])
    for w in words:
        url = id_img.get(w.get("id"), "")
        if not url:
            url = word_img.get((w.get("word") or "").strip().lower(), "")
        w["image_url"] = url
    counts = {"all": len(words), "core": 0, "advanced": 0, "basic": 0}
    for w in words:
        counts[w["tier_key"]] = counts.get(w["tier_key"], 0) + 1
    words.sort(key=lambda w: (TIER_ORDER.get(w["tier_key"], 9), w["word"].lower()))
    _DECK_WORDS_CACHE[cache_key] = (now, words, counts)
    return words, counts


@router.get("/words/{deck_key}")
def get_words(deck_key: str, limit: int = 20, offset: int = 0,
              tier: str = "all", sort: str = "tier", request: Request = None):
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    tier = (tier or "all").strip().lower()
    if tier not in ("all", "core", "advanced", "basic"):
        raise HTTPException(400, f"未知分层: {tier}")
    sort = (sort or "tier").strip().lower()
    if sort not in ("tier", "alpha"):
        raise HTTPException(400, f"未知排序: {sort}")
    db = request.app.state.db
    if deck_key not in {d["key"] for d in db.list_decks()}:
        raise HTTPException(404, f"未知词库: {deck_key}")

    # 全量取词做分层统计并缓存（原实现每个请求都重查全库+重排，切词库/翻页明显变慢）
    words_all, tier_counts = _deck_words_cached(db, deck_key)
    if tier == "all":
        words = words_all
    else:
        words = [w for w in words_all if w["tier_key"] == tier]
    if sort != "tier":
        words = sorted(words, key=lambda w: w["word"].lower())
    total = len(words)
    page = words[offset:offset + limit]
    page = _with_phonemes(page)
    for w in page:                                   # 句子成分色(2026-09)
        w["example_roles"] = roles_for(w.get("example", ""))
        w["countability"] = countability(w.get("word", ""))
        w["plural"] = plural(w.get("word", ""))
        w["multiclass"] = multiclass(w.get("word", ""))
    return {"deck_key": deck_key, "total": total, "offset": offset,
            "limit": limit, "tier_counts": tier_counts, "words": page}


@router.get("/vocab/detail")
def word_detail(word: str, request: Request):
    """单词详情（不背单词式）：词根词缀 + 派生词 + 熟词僻义 + 音标释义。"""
    from ..core.word_affix import analyze as affix_analyze, related_words as affix_related
    from ..core.word_examples import examples_for
    from ..core.word_collocations import get as coll_get
    w = (word or "").strip()
    poly = next((p for p in vocab_features.polysemy()
                 if p["word"].lower() == w.lower()), None)
    phonetic = meaning = ""
    if w:
        db = request.app.state.db
        row = db._query(
            "SELECT phonetic, meaning FROM words WHERE LOWER(word)=? LIMIT 1", (w.lower(),))
        if row:
            phonetic = row[0][0] or ""
            meaning = row[0][1] or ""
    return {"word": w, "phonetic": phonetic, "meaning": meaning,
            "affix": affix_analyze(w) if w else None,
            "related": affix_related(w) if w else [],
            "polysemy": poly,
            "homophone": mem_homophone(w),
            "confusable": mem_confusable(w),
            "word_forms": forms_lookup(w),
            "countability": countability(w),
            "plural": plural(w),
            "multiclass": multiclass(w),
            "collocations": coll_get(w) if w else [],
            "examples": attach(examples_for(w, ""))}


@router.get("/words/{deck_key}/search")
def search_words(deck_key: str, q: str, limit: int = 60, offset: int = 0,
                 request: Request = None):
    db = request.app.state.db
    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))
    words, total = db.search_words_page(deck_key, q.strip(), limit=limit, offset=offset)
    words = _with_phonemes(vocab_features.with_tier(words))
    for w in words:                                 # 兼类/可数性/复数(2026-09, 与浏览列表同口径)
        w["countability"] = countability(w.get("word", ""))
        w["plural"] = plural(w.get("word", ""))
        w["multiclass"] = multiclass(w.get("word", ""))
    return {"deck_key": deck_key, "query": q, "count": total, "total": total,
            "offset": offset, "limit": limit, "words": words}
