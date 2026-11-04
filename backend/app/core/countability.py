# -*- coding: utf-8 -*-
"""名词可数性服务(2026-09): word → "C"可数 / "U"不可数 / "B"均可 / None(非名词或未标)。

数据 app/data/word_countability.json 由 research/_build_countability.py 生成(AI 批量标注)。
"""
import json
from pathlib import Path

_DATA = None


def _map() -> dict:
    global _DATA
    if _DATA is None:
        try:
            p = Path(__file__).resolve().parent.parent / "data" / "word_countability.json"
            _DATA = json.loads(p.read_text(encoding="utf-8")).get("countability", {})
        except Exception:
            _DATA = {}
    return _DATA


def countability(word: str) -> str:
    """返回 C/U/B, 无标注返回空串。"""
    return _map().get((word or "").lower(), "") or _map().get((word or ""), "")
