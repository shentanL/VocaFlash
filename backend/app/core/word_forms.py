# -*- coding: utf-8 -*-
"""单词变形家族（词性转换）：decide → decision/decisive/decisively。
浙江专升本必考的"用所给词适当形式填空"就是考这个。索引所有变形，搜任意形式都能返回整个家族。"""
import json
import threading
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data" / "word_forms.json"
_lock = threading.Lock()
_cache: dict | None = None   # {"forms": [...], "index": {form_lower: family_dict}}
_INDEX: dict = {}


def _load() -> dict:
    """返回 {forms, index}，index: 任意变形(小写) -> 家族 dict。"""
    global _cache
    with _lock:
        if _cache is None:
            try:
                forms = json.loads(_DATA.read_text(encoding="utf-8")).get("forms", [])
            except Exception:
                forms = []
            index: dict = {}
            for fam in forms:
                for x in fam.get("forms", []):
                    index.setdefault(x.get("form", "").strip().lower(), fam)
            _cache = {"forms": forms, "index": index}
    return _cache


def lookup(word: str) -> dict | None:
    """按任意变形查整个词族。返回 {base, zh, forms:[{pos,form,zh}], hits:[命中形式]}。"""
    if not word:
        return None
    w = word.strip().lower()
    fam = _load()["index"].get(w)
    if fam is None:
        return None
    return {"base": fam.get("base", ""), "zh": fam.get("zh", ""),
            "forms": fam.get("forms", []), "hit": w}
