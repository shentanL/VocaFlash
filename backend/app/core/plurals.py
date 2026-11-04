# -*- coding: utf-8 -*-
"""名词复数服务(2026-09): word → 复数形式; 不可数/未标返回空串。"""
import json
from pathlib import Path

_DATA = None


def _map() -> dict:
    global _DATA
    if _DATA is None:
        try:
            p = Path(__file__).resolve().parent.parent / "data" / "word_plurals.json"
            _DATA = json.loads(p.read_text(encoding="utf-8")).get("plurals", {})
        except Exception:
            _DATA = {}
    return _DATA


def plural(word: str) -> str:
    w = (word or "").lower()
    r = _map().get(w) or _map().get(word or "")
    return r.get("plural", "") if isinstance(r, dict) else ""
