# -*- coding: utf-8 -*-
"""浙江专升本专题 API：熟词僻义 / 高频词组（分页 + 搜索）。"""
from fastapi import APIRouter, Query

from .. import vocab_features
from ..core.phrases import load_detail

router = APIRouter(prefix="/api/zsb", tags=["zsb-features"])


@router.get("/polysemy")
def get_polysemy(limit: int = 20, offset: int = 0, q: str = ""):
    items = vocab_features.search(vocab_features.polysemy(), q, ("word", "common", "uncommon"))
    total = len(items)
    items = items[offset:offset + max(1, min(limit, 100))]
    from ..core.multiclass import multiclass
    for it in items:                              # 兼类(2026-09, 多义词的词也上色)
        it["multiclass"] = multiclass(it.get("word", ""))
    return {"kind": "polysemy", "total": total, "offset": offset, "limit": limit,
            "items": items}


@router.get("/irregular")
def get_irregular(q: str = ""):
    items = vocab_features.search(vocab_features.irregular(), q, ("en", "zh", "tip"))
    return {"kind": "irregular", "total": len(items), "items": items}


@router.get("/phrases")
def get_phrases(limit: int = 20, offset: int = 0, q: str = "", cat: str = ""):
    items = vocab_features.search(vocab_features.phrases(), q, ("phrase", "meaning"))
    cat = (cat or "").strip()
    if cat and cat != "all":
        items = [it for it in items if it.get("cat", "") == cat]
    total = len(items)
    items = items[offset:offset + max(1, min(limit, 100))]
    _detail = load_detail()
    for it in items:                              # 合并详细讲解(2026-09: 例句/用法/辨析, 词库页固定搭配显示全)
        d = _detail.get(it.get("phrase", ""))
        if d:
            exs = d.get("examples") or []
            if exs:
                it["example"] = exs[0]["en"]
                it["example_cn"] = exs[0]["cn"]
            parts = []
            if d.get("usage"):
                parts.append(d["usage"])
            if d.get("diff"):
                parts.append("辨析：" + d["diff"])
            it["note"] = "；".join(parts)
    return {"kind": "phrases", "total": total, "offset": offset, "limit": limit,
            "items": items}

