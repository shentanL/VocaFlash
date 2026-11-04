# -*- coding: utf-8 -*-
"""修正 14 条词性明显标错的短语分类(类似 all the time 的硬乌龙)。"""
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"

# 人工核对的硬错误: 短语 -> 正确分类
FIX = {
    "all but": "副词短语",          # 几乎(副词短语)
    "all over": "副词短语",          # 到处
    "anything but": "副词短语",      # 决不
    "every now and then": "副词短语",  # 时不时
    "every other day": "副词短语",   # 每隔一天
    "as a whole": "副词短语",        # 总体上
    "first of all": "副词短语",      # 首先
    "face to face": "副词短语",      # 面对面(无动词)
    "be opposed to": "be+形+介词",   # be + opposed(形容词) + to
    "day by day": "副词短语",        # 一天天地
    "one by one": "副词短语",        # 一个一个地
    "turn one's back on sb.": "动词短语",  # turn 是动词
    "call sb. names": "动词短语",    # call 是动词
    "be carried away": "动词短语",   # 被动动词短语
}

# 1) zsb_phrases.json
z = json.loads((DATA / "zsb_phrases.json").read_text(encoding="utf-8"))
n = 0
for it in z:
    if it["phrase"] in FIX:
        it["cat"] = FIX[it["phrase"]]
        n += 1
json.dump(z, open(DATA / "zsb_phrases.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"zsb_phrases 修正 {n} 条")

# 2) phrase_core500.json
core = json.loads((DATA / "phrase_core500.json").read_text(encoding="utf-8"))
for it in core:
    if it["phrase"] in FIX:
        it["cat"] = FIX[it["phrase"]]
json.dump(core, open(DATA / "phrase_core500.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 3) phrase_detail.json
detail = json.loads((DATA / "phrase_detail.json").read_text(encoding="utf-8"))
for ph, v in detail.items():
    if ph in FIX:
        v["cat"] = FIX[ph]
json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("修正后分类:", dict(Counter(it["cat"] for it in z)))
