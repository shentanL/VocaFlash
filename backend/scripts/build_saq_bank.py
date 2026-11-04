# -*- coding: utf-8 -*-
"""生成「篇章问答（Short Answer Questions）」专项训练：从浙江近年真题阅读篇章提取原文，
配上简短问答（答案不超过 10 词），合并进 exam_bank.json 作为一张专项试卷。
用法: python scripts/build_saq_bank.py
"""
import json
from pathlib import Path

BANK = Path.cwd() / "backend" / "app" / "data" / "exam_bank.json"

# (真题 source, 小节标题关键字) -> [(question, answer), ...]
SAQ = {
    ("2023_浙江_新迈", "Passage One"): [
        ("When did the 2023 China Cross-Border E-Commerce Trade Fair open?",
         "On March 18."),
        ("Which products of Fuyue Daily Necessities attracted many international buyers?",
         "Bamboo products."),
        ("How many booths did Dou Weiyong have at the fair this year?",
         "Three booths."),
        ("Which city is Beijing Meida Technology Co. based in?",
         "Beijing."),
        ("What will Zhang Bin bring more of to the overseas market?",
         "Products featuring traditional Chinese culture."),
    ],
    ("2022_浙江_新迈", "Passage One"): [
        ("Why did the writer quit soccer at first?",
         "Her grandmother worried about treatment costs."),
        ("What did the PE teacher buy for the writer?",
         "A bike."),
        ("What did the writer regret not doing?",
         "Finishing college."),
        ("When did the writer get her bachelor's degree?",
         "In 2020."),
        ("What spirit does the writer want to teach her students?",
         "Unity and never giving up."),
    ],
    ("2021_浙江_新迈", "Passage One"): [
        ("How many people lived in the writer's house?",
         "Seven people."),
        ("What was the writer's first record?",
         "The Legend of Billie Holiday."),
        ("How old was Billie Holiday when she started singing in clubs?",
         "Sixteen."),
        ("What did the writer use as her vocal coaches?",
         "The records."),
        ("What did Billie Holiday inspire the writer to have?",
         "Confidence to go for it."),
    ],
}

bank = json.loads(BANK.read_text(encoding="utf-8"))
bank = [e for e in bank if e.get("source") != "篇章问答_专项训练"]

new_sections = []
for (src, kw), qas in SAQ.items():
    exam = next(e for e in bank if e["source"] == src)
    sec = next(s for s in exam["sections"]
               if s["type"] == "reading" and kw.lower() in s["title"].lower())
    questions = [{"no": i + 1, "type": "saq", "question": q,
                  "answer": a} for i, (q, a) in enumerate(qas)]
    new_sections.append({
        "type": "saq",
        "title": f"篇章问答 · {kw}（{src.split('_')[0]} 真题篇章）",
        "passage": sec["passage"],
        "questions": questions,
    })

entry = {
    "source": "篇章问答_专项训练",
    "title": "篇章问答专项训练（综合测试 · 5题×2分=10分，答案≤10词）",
    "year": 2025,
    "province": "浙江",
    "sections": new_sections,
}
bank.append(entry)
BANK.write_text(json.dumps(bank, ensure_ascii=False, indent=2), encoding="utf-8")
print("saq sections:", len(new_sections))
print("saq total questions:", sum(len(s["questions"]) for s in new_sections))
print("exam_bank total exams:", len(bank))
