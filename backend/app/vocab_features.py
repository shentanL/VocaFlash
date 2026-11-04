# -*- coding: utf-8 -*-
"""浙江专升本专题库加载器：熟词僻义 / 高频词组 + 词库分层（考纲重点：一词多义、熟词僻义、短语搭配）。"""
import json
import threading
from pathlib import Path

_DATA_DIR = Path(__file__).resolve().parent / "data"
_LOCK = threading.RLock()
_CACHE: dict[str, list[dict]] = {}

TIER_LABEL = {"basic": "基础", "core": "核心", "advanced": "提高"}
TIER_ORDER = {"core": 0, "advanced": 1, "basic": 2}


def _load(name: str) -> list[dict]:
    with _LOCK:
        if name not in _CACHE:
            _CACHE[name] = json.loads((_DATA_DIR / name).read_text(encoding="utf-8"))
        return _CACHE[name]


def _word_sets() -> dict[str, set[str]]:
    """中考/四级词表集合，用于把专升本词库分层（懒加载缓存）。"""
    key = "_word_sets"
    with _LOCK:
        if key in _CACHE:
            return _CACHE[key]
        zk = {w["word"].lower() for w in _load("vocab_zhongkao.json")}
        cet = {w["word"].lower() for w in _load("vocab_cet4.json")}
        _CACHE[key] = {"zhongkao": zk, "cet4": cet}
        return _CACHE[key]


def tier_of(word: str) -> str:
    """基础=与中考重叠；核心=专升本新增且四六级也考；提高=专升本独有/偏难。"""
    w = (word or "").lower()
    sets = _word_sets()
    if w in sets["zhongkao"]:
        return "basic"
    if w in sets["cet4"]:
        return "core"
    return "advanced"


def with_tier(items: list[dict]) -> list[dict]:
    for it in items:
        t = tier_of(it.get("word", ""))
        it["tier_key"] = t
        it["tier"] = TIER_LABEL[t]
    return items


def _example_index() -> dict[str, dict]:
    """主词库（中考/专升本/四级）word -> {example, example_cn}，用于净化美漫台词例句。"""
    key = "_example_index"
    with _LOCK:
        if key in _CACHE:
            return _CACHE[key]
        idx: dict[str, dict] = {}
        for name in ("vocab_zhongkao.json", "vocab_zhuanshengben.json", "vocab_cet4.json"):
            for w in _load(name):
                ex = (w.get("example") or "").strip()
                if ex:
                    idx.setdefault(w["word"].lower(), {"example": ex, "example_cn": (w.get("example_cn") or "").strip()})
        _CACHE[key] = idx
        return _CACHE[key]


def _base_form(w: str) -> str:
    """简单词形还原：going->go, zombies->zombie, knows->know, tries->try。"""
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("ing") and len(w) > 4:
        return w[:-3]
    if w.endswith("ed") and len(w) > 3:
        return w[:-2]
    if w.endswith("es") and len(w) > 3:
        return w[:-2]
    if w.endswith("s") and len(w) > 2:
        return w[:-1]
    return ""


def clean_example(entry: dict) -> dict:
    """背单词/词库展示用：若词条例句是美漫台词（带 example_video），
    换成主词库里的词典例句（找不到就清空例句），避免台词污染学习场景（美漫页仍保留原声）。"""
    if not entry.get("example_video"):
        return entry
    idx = _example_index()
    w = (entry.get("word") or "").lower()
    hit = idx.get(w)
    if not hit:
        base = _base_form(w)
        if base:
            hit = idx.get(base)
    out = dict(entry)
    if hit:
        out["example"] = hit["example"]
        out["example_cn"] = hit["example_cn"]
    else:
        out["example"] = ""
        out["example_cn"] = ""
    return out


def polysemy() -> list[dict]:
    return _load("zsb_polysemy.json")


def phrases() -> list[dict]:
    return _load("zsb_phrases.json")


def irregular() -> list[dict]:
    """必背变形：高频不规则复数 / 不规则动词 / 不规则比较级最高级。"""
    return _load("zsb_irregular.json")


def search(items: list[dict], q: str, keys: tuple[str, ...]) -> list[dict]:
    q = (q or "").strip().lower()
    if not q:
        return items
    return [it for it in items if any(q in str(it.get(k, "")).lower() for k in keys)]
