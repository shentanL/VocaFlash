# -*- coding: utf-8 -*-
"""句子成分角色服务(2026-09): en 原文 → 词级角色数组 [S/V/O/P/Z...]。

数据 app/data/sentence_roles.json 由 research/_build_sentence_roles.py 生成(AI 离线标注)。
全站例句统一经此查角色 —— 教程例句卡/词库例句/查词卡/例句列表都注入 roles 供前端着色。
"""
import json
from pathlib import Path

_DATA = None


def _map() -> dict:
    global _DATA
    if _DATA is None:
        try:
            p = Path(__file__).resolve().parent.parent / "data" / "sentence_roles.json"
            _DATA = json.loads(p.read_text(encoding="utf-8")).get("roles", {})
        except Exception:
            _DATA = {}
    return _DATA


def roles_for(en: str) -> list:
    """返回该句的词级角色(无标注返回空表, 前端不上色)。"""
    return _map().get(en or "") or []


def attach(examples):
    """给例句 dict 列表原地附 roles 字段({en,cn,src} 或含 en 的任意 dict)。"""
    for e in examples or []:
        if isinstance(e, dict) and e.get("en"):
            e["roles"] = roles_for(e["en"])
    return examples
