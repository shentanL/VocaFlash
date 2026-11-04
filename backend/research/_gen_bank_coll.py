# -*- coding: utf-8 -*-
"""生成词搭配数据(阶段1: 真题高频词组反挂到词表词)。

规则: 每条 zsb_phrases(1365 真题高频词组)归属到词组中"最长的实词"主词
(跳过功能词), 支持 s/es/ed/ing/d 词干匹配。输出 map: {word: [{p, m, cat}]}
"""
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ph = json.loads((BASE / "app/data/zsb_phrases.json").read_text(encoding="utf-8"))
db = sqlite3.connect(BASE / "vocabflash.db")
rows = db.execute(
    "SELECT word, exam_freq FROM words w JOIN decks d ON d.id=w.deck_id").fetchall()
word2freq = {r[0].lower(): r[1] for r in rows}
wordset = set(word2freq)
FUNC = set("a an the to of for on in at by with from into onto about as if or and but so be is are was were do does did done d not no yes it its this that these those i you he she we they my your his her their our me him us them".split())

def stem_ok(t: str, base: str) -> bool:
    t = t.lower().rstrip("'")
    if t == base:
        return True
    for suf in ("ing", "ed", "es", "s", "d"):
        if len(t) > len(suf) and t.endswith(suf) and t[:len(t) - len(suf)] == base:
            return True
    if t.endswith("ying") and t[:-4] + "y" == base:
        return True
    if t.endswith("ied") and t[:-3] + "y" == base:
        return True
    if base.endswith("e") and t == base + "ing":
        return True
    return False

def toks(s):
    return re.findall(r"[a-z][a-z'-]*", (s or "").lower())

by_word = defaultdict(list)
unmatched = 0
for it in ph:
    phrase = it.get("phrase", "")
    meaning = it.get("meaning", "")
    cat = it.get("cat", "")
    ts = toks(phrase)
    cands = [t for t in ts if t in wordset and t not in FUNC]
    if not cands:
        # 屈折变体: 词组里的词形是词表词的 s/es/ed/ing 变体
        cands = [t for t in ts if t not in FUNC
                 and any(stem_ok(t, b) for b in wordset if b not in FUNC)]
    if not cands:
        unmatched += 1
        continue
    main = max(cands, key=len)
    by_word[main].append({"p": phrase, "m": meaning, "cat": cat or "高频词组"})

# 排序: 高频词在前, 词组按考试词频高的主词优先
out = {}
for w, lst in by_word.items():
    lst = sorted(lst, key=lambda x: x["m"])
    out[word2freq.get(w, 0)] = out.get(word2freq.get(w, 0), [])
    out[word2freq.get(w, 0)].append((w, lst))

final = {}
for f in sorted(out, reverse=True):
    for w, lst in out[f]:
        final[w] = lst

(BASE / "research/bank_coll.json").write_text(
    json.dumps({"count": len(final), "total_phrases": sum(len(v) for v in final.values()),
                "map": final}, ensure_ascii=False), encoding="utf-8")
print(f"反挂完成: {len(final)} 词被覆盖 | 共 {sum(len(v) for v in final.values())} 条词组 | 未归属词组 {unmatched}")
sample = list(final)[:8]
for w in sample:
    print(f"  {w}({word2freq.get(w,0)}) ->", [(x['p'], x['m']) for x in final[w]][:3])
