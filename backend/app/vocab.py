# -*- coding: utf-8 -*-

# 词库可见性(2026-09 CEO 拍板: 基础/核心/提高三层全部解开显示):
# 中考=基础 / 专升本=核心 / 四级=提分。None = 三档全显示。
VISIBLE_DECKS = None

"""内置三档词库惰性加载器。
数据源: KyleBing/english-vocabulary (json-sentence, MIT)，经 scripts/build_vocab.py 转换。
"""
import json
import threading
from pathlib import Path

_DATA_DIR = Path(__file__).resolve().parent / "data"
_LOCK = threading.Lock()
_CACHE: dict[str, list[dict]] = {}

LEVEL_META = {
    "zhongkao": {
        "name": "中考词汇",
        "level": 1,
        "description": "中考英语考纲词汇，查漏补缺打基础",
    },
    "zhuanshengben": {
        "name": "专升本词汇",
        "level": 2,
        "description": "浙江省专升本/三级考纲词汇 4183 词（含真实考纲词），备考核心",
    },
    "cet4": {
        "name": "四级词汇",
        "level": 3,
        "description": "CET-4 考纲词汇，进阶提升",
    },
}


def load_level(level: str) -> list[dict]:
    """惰性加载单档词库（线程安全，带缓存）。"""
    if level not in LEVEL_META:
        raise KeyError(f"未知词库级别: {level}")
    with _LOCK:
        if level not in _CACHE:
            path = _DATA_DIR / f"vocab_{level}.json"
            _CACHE[level] = json.loads(path.read_text(encoding="utf-8"))
        return _CACHE[level]


def all_levels() -> list[str]:
    return list(LEVEL_META.keys())
