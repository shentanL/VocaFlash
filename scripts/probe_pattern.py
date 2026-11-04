# -*- coding: utf-8 -*-
"""探测：统计 '动词+sb+to do' 句型在真题中的出现次数"""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
exam_files = ["exam_bank.json","exam_2024_zj_full.json","exam_2025_zj_full.json","exam_full_zj.json"]
texts = []
for fn in exam_files:
    with open("backend/app/data/"+fn, encoding="utf-8") as f:
        d = json.load(f)
    texts.append(json.dumps(d, ensure_ascii=False))
FULL = "\n".join(texts).lower()

# 测试一组动词的 sb+to do 句型出现次数
verbs = ["tell","ask","want","advise","allow","encourage","expect","force","invite","order",
         "remind","warn","persuade","teach","cause","get","help","make","let","have","see","hear"]
pronouns = "me|you|him|her|us|them|it|himself|herself|themselves"
for v in verbs:
    # 动词形态：原形/第三人称/过去式/过去分词/ing
    forms = [v]
    if v.endswith("e"):
        forms += [v+"d", v.rstrip("e")+"ing"]
    else:
        forms += [v+"s", v+"ed", v+"ing"]
        # y->ied
        if v.endswith("y"):
            forms += [v[:-1]+"ied"]
    if v == "tell": forms += ["told"]
    if v == "ask": forms += ["asked"]
    if v == "get": forms += ["got","gotten"]
    if v == "make": forms += ["made"]
    if v == "let": forms += ["let"]
    if v == "have": forms += ["had"]
    if v == "see": forms += ["saw"]
    if v == "hear": forms += ["heard"]
    if v == "teach": forms += ["taught"]
    if v == "bring": forms += ["brought"]
    pat = r"\b(" + "|".join(sorted(set(forms), key=len, reverse=True)) + r")\s+(" + pronouns + r")\s+to\b"
    n = len(re.findall(pat, FULL))
    print(f"{v:<12} sb+to do 句型出现: {n}")
