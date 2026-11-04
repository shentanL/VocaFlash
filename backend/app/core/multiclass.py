# -*- coding: utf-8 -*-
"""一词多词性(兼类词)服务(2026-09): word -> "nv"/"an"/"av"/"adj_v"/"na"/"pv"/"cv"/"triple"/"multi" 或空串。

数据 app/data/word_multiclass.json 由 research/_build_multiclass.py 生成
(从词库 meaning 解析词性前缀, 实词性>=2 判定兼类)。
"""
import json
from pathlib import Path

_DATA = None


def _map() -> dict:
    global _DATA
    if _DATA is None:
        try:
            p = Path(__file__).resolve().parent.parent / "data" / "word_multiclass.json"
            _DATA = json.loads(p.read_text(encoding="utf-8")).get("multiclass", {})
        except Exception:
            _DATA = {}
    return _DATA


def multiclass(word: str) -> str:
    """返回兼类码, 无标注返回空串。"""
    return _map().get((word or "").lower(), "")
