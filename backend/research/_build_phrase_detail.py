# -*- coding: utf-8 -*-
"""合并核心 500 固定搭配的完整数据: 释义 + 双语例句(有道+海词) + 英文例句(GitHub) + 同义词 + 用法/辨析(AI)。
输出 app/data/phrase_detail.json: {phrase: {...}}
"""
import json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"

core = json.load(open(DATA / "phrase_core500.json", encoding="utf-8"))
final_ex = json.load(open(DATA / "phrase_examples_final.json", encoding="utf-8"))
yd_syno = json.load(open(DATA / "phrase_examples_yd.json", encoding="utf-8"))
usage = json.load(open(DATA / "phrase_usage.json", encoding="utf-8"))
en_ex = json.load(open(DATA / "phrase_en_examples.json", encoding="utf-8"))

def norm(p):
    p = p.lower().strip()
    p = re.sub(r"(sb\.?|sth\.?|somebody|something|somewhere|doing sth\.?|to do sth\.?|one's|one|sb's|doing)", " ", p)
    return re.sub(r"\s+", " ", p).strip(" .")

def match_en(phrase):
    """匹配 GitHub 英文例句: 短语或其前缀"""
    ph = norm(phrase)
    if ph in en_ex:
        return en_ex[ph]
    for g in sorted(en_ex, key=len, reverse=True):
        if ph.startswith(g + " ") or ph == g:
            return en_ex[g]
    return []

detail = {}
for it in core:
    ph = it["phrase"]
    # 双语例句: 已过滤伪例句 + AI 补全(phrase_examples_final)
    exs = final_ex.get(ph, [])
    # 同义词
    synonyms = (yd_syno.get(ph, {}) or {}).get("synonyms", []) if isinstance(yd_syno.get(ph, {}), dict) else []
    # 用法/辨析
    u = usage.get(ph, {})
    if not isinstance(u, dict):
        u = {}
    detail[ph] = {
        "meaning": it.get("meaning", ""),
        "cat": it.get("cat", ""),
        "examples": exs[:6],
        "en_examples": match_en(ph)[:4],
        "synonyms": synonyms,
        "usage": u.get("usage", ""),
        "diff": u.get("diff", ""),
    }

json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# 统计
n_ex = sum(1 for v in detail.values() if v["examples"])
n_usage = sum(1 for v in detail.values() if v["usage"])
n_diff = sum(1 for v in detail.values() if v["diff"])
n_syn = sum(1 for v in detail.values() if v["synonyms"])
n_en = sum(1 for v in detail.values() if v["en_examples"])
print(f"共 {len(detail)} 条: 有双语例句 {n_ex}, 有英文例句 {n_en}, 有同义词 {n_syn}, 有用法 {n_usage}, 有辨析 {n_diff}")
