# -*- coding: utf-8 -*-
"""刘晓燕式记忆工具：谐音记忆 + 形近词辨析（背单词/词库卡片共用）。"""
import json
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
_lock = threading.Lock()
_cache: dict = {}


def _load() -> dict:
    with _lock:
        if "homophone" not in _cache:
            try:
                _cache["homophone"] = json.loads((_DATA / "homophone_mnemonics.json").read_text(encoding="utf-8"))["mnemonics"]
            except Exception:
                _cache["homophone"] = []
            try:
                _cache["confusable"] = json.loads((_DATA / "confusable_words.json").read_text(encoding="utf-8"))["groups"]
            except Exception:
                _cache["confusable"] = []
    return _cache


def homophone(word: str) -> dict | None:
    """谐音/联想记忆：按单词精确匹配。"""
    if not word:
        return None
    w = word.strip().lower()
    for m in _load().get("homophone", []):
        if m.get("word", "").lower() == w:
            return {"word": m["word"], "phon": m.get("phon", ""), "text": m.get("text", "")}
    return None


def confusable(word: str) -> list[dict] | None:
    """形近词辨析：返回包含该词的所有辨析组。"""
    if not word:
        return None
    w = word.strip().lower()
    out = []
    for g in _load().get("confusable", []):
        ws = [x.lower() for x in g.get("words", [])]
        if w in ws:
            out.append({"words": g.get("words", []), "zh": g.get("zh", ""),
                        "diff": g.get("diff", ""), "tip": g.get("tip", "")})
    return out or None


def confusable_groups() -> list[dict]:
    """全部形近词辨析组（复习队列干扰控制用：同组词不相邻）。"""
    return list(_load().get("confusable", []))