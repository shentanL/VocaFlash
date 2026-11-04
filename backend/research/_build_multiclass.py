# -*- coding: utf-8 -*-
"""构建一词多词性(兼类词)标注 app/data/word_multiclass.json。

从词库 DB 的 meaning 字段解析词性前缀, 实词性(n/v/adj/adv)>=2 判定兼类,
按组合分为 9 类。运行: cd backend && PYTHONPATH=. .venv/Scripts/python.exe research/_build_multiclass.py
"""
import json
import re
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "vocabflash.db"
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "word_multiclass.json"

POS_MAP = {"n": "n", "vt": "v", "vi": "v", "v": "v", "adj": "adj", "a": "adj",
           "adv": "adv", "ad": "adv", "prep": "prep", "conj": "conj", "int": "int",
           "num": "num", "pron": "pron", "art": "art", "abbr": "abbr"}
REAL = {"n", "v", "adj", "adv"}


def parse_pos(meaning: str) -> set:
    if not meaning:
        return set()
    pos = set()
    for m in re.finditer(r"(?<![A-Za-z])(n|vt|vi|v|adj|a|adv|ad|prep|conj|int|num|pron|art|abbr)\.", meaning):
        p = POS_MAP.get(m.group(1))
        if p:
            pos.add(p)
    return pos


def classify(pos: set) -> str:
    real = pos & REAL
    total = len(pos)
    if total >= 4:                                   # 四种及以上词性(含虚词)
        return "multi"
    if "conj" in pos and len(real) >= 1:             # 连词兼介词/副词
        return "cv"
    if "prep" in pos and "adv" in pos and len(real) <= 2:  # 纯小品词
        return "pv"
    if len(real) >= 3:                               # 三实词性
        return "triple"
    if real == {"n", "v"}:
        return "nv"
    if real == {"adj", "n"}:
        return "an"
    if real == {"adj", "v"}:
        return "adj_v"
    if real == {"adj", "adv"}:
        return "av"
    if real == {"adv", "n"}:
        return "na"
    return ""


def main():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    words = {}
    for r in conn.execute("SELECT word, meaning FROM words"):
        w = r["word"].lower().strip()
        if w not in words:
            words[w] = r["meaning"]
    conn.close()

    result, stats = {}, {}
    for w, meaning in words.items():
        code = classify(parse_pos(meaning))
        if code:
            result[w] = code
            stats[code] = stats.get(code, 0) + 1

    OUT.write_text(json.dumps({"multiclass": result}, ensure_ascii=False), encoding="utf-8")
    print(f"兼类词总数: {len(result)}")
    print("分类分布:", dict(sorted(stats.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
