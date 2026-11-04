# -*- coding: utf-8 -*-
"""从 exam_bank.json 提取真实浙江专升本 词汇/语法单选，并入 grammar_bank.json。"""
import json, io, re

exam = json.load(io.open("app/data/exam_bank.json", encoding="utf-8"))
g = json.load(io.open("app/data/grammar_bank.json", encoding="utf-8"))
questions = g.get("questions", g)

def clean(s):
    return re.sub(r"[\u200b\u00a0]", " ", s or "").strip()

added = 0
for paper in exam:
    year = paper.get("year", "")
    for sec in paper.get("sections", []):
        if sec.get("type") != "vocabulary":
            continue
        title = sec.get("title", "")
        for q in sec.get("questions", []):
            qs = clean(q.get("question", ""))
            if not qs:
                continue
            # 去重
            if any(ex.get("question", "") == qs for ex in questions):
                continue
            questions.append({
                "no": len(questions) + 1,
                "question": qs,
                "options": q.get("options") or {},
                "answer": (q.get("answer") or "").strip(),
                "category": "浙江真题·词汇语法",
                "translation": "",
                "explanation": "【真题】" + (paper.get("title", "") or "") + " · " + (title or "") + " 第 " + str(q.get("no", "?")) + " 题",
                "difficulty": 2,
                "tutorial_id": None,
                "hint": "",
                "mnemonic": "",
                "source": "浙江专升本真题",
            })
            added += 1

g["questions"] = questions
json.dump(g, open("app/data/grammar_bank.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added real 真题 questions:", added, "| total grammar bank:", len(questions))
