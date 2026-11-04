# -*- coding: utf-8 -*-
"""单词→高频词组搭配服务(2026-09): 读 app/data/word_collocations.json。

get(word) -> [{p, m, src}] | [] —— exact 词形优先, 屈折变体词干回退。
数据构建: scripts/build_word_collocations.py(真题词组置顶 + KyleBing 常考搭配)
"""
import json
import re
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent.parent / "app" / "data" / "word_collocations.json"
_lock = threading.Lock()
_map = None

_SUFFIXES = ("ing", "ed", "es", "s", "d")


def _stem_ok(t: str, b: str) -> bool:
    t = t.lower().rstrip("'")
    b = b.lower()
    if t == b:
        return True
    for suf in _SUFFIXES:
        if len(t) > len(suf) and t.endswith(suf) and t[:len(t) - len(suf)] == b:
            return True
    if t.endswith("ying") and t[:-4] + "y" == b:
        return True
    if t.endswith("ied") and t[:-3] + "y" == b:
        return True
    if b.endswith("e") and t == b + "ing":
        return True
    return False


def _load():
    global _map
    if _map is None:
        with _lock:
            if _map is None:
                try:
                    doc = json.loads(_DATA.read_text(encoding="utf-8"))
                    _map = doc.get("map") or {}
                except Exception:
                    _map = {}
    return _map


def get(word: str):
    """按词形查搭配; 无 exact 时做词干回退(decisions→decision, decided→decide)。"""
    if not word:
        return []
    m = _load()
    wl = (word or "").strip().lower().rstrip("'")
    if wl in m:
        return m[wl]
    # 屈折变体回退: 找所有候选主词中第一个命中
    for cand, items in m.items():
        if cand != wl and _stem_ok(wl, cand) and len(cand) >= 3:
            return items
    return []


def src_count(word: str):
    """返回 (真题条数, 总条数) —— 用于前端标记。"""
    items = get(word)
    z = sum(1 for it in items if it.get("src") == "真题")
    return z, len(items)
