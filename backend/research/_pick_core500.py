# -*- coding: utf-8 -*-
"""核心 500 固定搭配: 排除基础类, 去变体, 按「组成实词的真题频次」降序排序取前 500(均衡覆盖各类)。"""
import json, re
from collections import Counter
from app.db import VocabDB

z = json.load(open("app/data/zsb_phrases.json", encoding="utf-8"))
CORE_CATS = ["动词短语", "固定句式", "be+形+介词", "使役/感官动词", "只接 to do",
             "只接 doing", "to doing 易混", "动词+sb+to do", "介词短语"]
core = [it for it in z if it.get("cat") in CORE_CATS]

db = VocabDB("vocabflash.db")
freq = {}
for row in db._query("SELECT word, MAX(COALESCE(exam_freq,0)) FROM words GROUP BY word"):
    freq[(row[0] or "").lower()] = row[1] or 0
db.close()

STOP = {"sb", "sth", "sb's", "to", "do", "doing", "one", "one's", "of", "for", "in",
        "on", "at", "with", "without", "by", "about", "the", "a", "an", "and", "or",
        "from", "up", "down", "off", "out", "away", "back", "over", "into", "onto",
        "be", "not", "no", "as", "than", "so", "that", "which", "it", "them",
        "somebody", "something", "one", "ones", "someone"}

def norm(p):
    p = p.lower().strip()
    p = re.sub(r"(sb\.?|sth\.?|somebody|something|somewhere|doing sth\.?|to do sth\.?|one's|one|sb's|doing)", " ", p)
    p = re.sub(r"\s+", " ", p).strip(" .")
    return p

def core_score(phrase):
    toks = re.findall(r"[a-z']+", phrase.lower())
    real = [t for t in toks if t not in STOP]
    return max((freq.get(t, 0) for t in real), default=0)

seen = set()
dedup = []
for it in core:
    k = (it["cat"], norm(it["phrase"]))
    if k in seen:
        continue
    seen.add(k)
    it = dict(it)
    it["_score"] = core_score(it["phrase"])
    dedup.append(it)

dedup.sort(key=lambda x: (-x["_score"], x["phrase"]))
core500 = [{k: v for k, v in it.items() if not k.startswith("_")} for it in dedup[:500]]

json.dump(core500, open("app/data/phrase_core500.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("核心清单:", len(core500), "条")
print("分类分布:", dict(Counter(it["cat"] for it in core500)))
print("前 20:", [it["phrase"] for it in core500[:20]])
