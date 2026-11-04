# -*- coding: utf-8 -*-
"""多例句真实语境库（不背单词式沉浸）：按单词取 2-3 个真实例句。

数据源 backend/app/data/word_examples.json（scripts/build_word_examples.py 生成）：
词典例句 + 专升本真题真实句 + 跨词库词典句，全部真实、不含美漫台词。
"""
import json
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data" / "word_examples.json"
_lock = threading.Lock()
_cache = None


def _load() -> dict:
    global _cache
    if _cache is None:
        with _lock:
            if _cache is None:
                _cache = json.loads(_DATA.read_text(encoding="utf-8"))
    return _cache


def examples_for(word: str, fallback_en: str = "", fallback_cn: str = "") -> list[dict]:
    """返回该单词的例句列表（>=1 条，最多 3 条）。

    保证词库自带词典例句永远排第一，再从多例句库追加真实语境（真题/跨词库），
    缺省时回退词典单例句。
    """
    key = (word or "").strip().lower()
    base = [{"en": fallback_en, "cn": fallback_cn or "", "src": "词典"}] if fallback_en else []
    exs = _load().get(key)
    if not exs:
        return base
    seen = {e["en"].strip().lower() for e in base}
    extra = [e for e in exs if e["en"].strip().lower() not in seen]
    return (base + extra)[:3]
