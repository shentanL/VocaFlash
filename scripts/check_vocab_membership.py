# -*- coding: utf-8 -*-
"""检查零命中标准动词是否在专升本/四级词库内"""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")

def loadset(path):
    s = set()
    with open(path, encoding="utf-8") as f:
        for w in json.load(f):
            word = (w.get("word") or "").lower().strip()
            if word: s.add(word)
    return s

zsb = loadset("backend/app/data/vocab_zhuanshengben.json")
cet = loadset("backend/app/data/vocab_cet4.json")
zk = loadset("backend/app/data/vocab_zhongkao.json")

zero_verbs = ["arise arose arisen","bid bid bid","bind bound bound","bleed bled bled","cast cast cast",
 "cling clung clung","creep crept crept","dig dug dug","flee fled fled","fling flung flung",
 "forbid forbade forbidden","forgive forgave forgiven","forsake forsook forsaken","freeze froze frozen",
 "kneel knelt knelt","overhear overheard overheard","overthrow overthrew overthrown","sew sewed sewn",
 "shrink shrank shrunk","sink sank sunk","slide slid slid","sling slung slung","sow sowed sown",
 "spin spun spun","spit spat spat","split split split","spoil spoilt spoilt","sting stung stung",
 "stride strode stridden","strive strove striven","swear swore sworn","sweep swept swept",
 "swell swelled swollen","swing swung swung","thrust thrust thrust","tread trod trodden",
 "uphold upheld upheld","weave wove woven","weep wept wept","wind wound wound",
 "withhold withheld withheld","wring wrung wrung"]

print("=== 在词库内的零命中标准动词（建议补）===")
for s in zero_verbs:
    base = s.split()[0]
    where = []
    if base in zsb: where.append("专升本")
    if base in cet: where.append("四级")
    if base in zk: where.append("中考")
    if where:
        print(f"  {base:<12} in: {','.join(where)}")
print()
print("=== 不在任何词库（跳过）===")
out = []
for s in zero_verbs:
    base = s.split()[0]
    if base not in zsb and base not in cet and base not in zk:
        out.append(base)
print(", ".join(out))
