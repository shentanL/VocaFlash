# -*- coding: utf-8 -*-
"""迁移：用修复后的解析器重新导入 Day 2.docx（旧解析吞掉翻译题、小节乱套）。

旧解析把 "Passage 2"/"七选五"/"四、翻译" 等嵌在选项行尾的小节标题漏掉，
并把无缩进续行过度合并，导致 26 道题里 Passage 2 上下文错乱、七选五被拆碎、
翻译题全部丢失。本脚本删除旧 26 题，重新解析为 35 道正确题目。
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.core.doc_reader import docx_text
from app.core import question_parser

SRC = Path(r"D:\26暑假作业和答案(1)\26暑假作业和答案\26暑假每周作业\Week 1\Day 2.docx")
DB = Path(__file__).resolve().parent.parent / "vocabflash.db"


def main() -> None:
    if not SRC.exists():
        print("SKIP: 找不到", SRC)
        return
    text = docx_text(SRC.read_bytes())
    qs = question_parser.split_document(text)

    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # 删除旧的 Day 2 自建题 + 引用它的练习会话
    cur.execute("DELETE FROM custom_questions WHERE source='Day 2.docx'")
    deleted = cur.rowcount
    cur.execute("SELECT session_id, state FROM practice_sessions WHERE kind='custom'")
    for r in cur.fetchall():
        try:
            st = json.loads(r["state"])
        except Exception:
            continue
        if any((q.get("source") or "") == "Day 2.docx" for q in st.get("questions", [])):
            cur.execute("DELETE FROM practice_sessions WHERE session_id=?", (r["session_id"],))
            print("deleted stale session", r["session_id"])
    con.commit()

    # 插入新题
    items = []
    for q in qs:
        question = (q.get("question") or "").strip()
        if not question:
            continue
        opts = q.get("options") or {}
        ctx = q.get("context") or ""
        qtype = question_parser.classify_qtype(question, opts, ctx, q.get("section") or "")
        items.append({
            "question": question, "options": opts,
            "correct_answer": "", "explanation": "",
            "category": "", "qtype": qtype,
            "difficulty": 2, "image_path": "",
            "source": "Day 2.docx", "context": ctx,
        })
    cur.executemany(
        "INSERT INTO custom_questions(question, options, correct_answer, explanation, category,"
        " image_path, source, context, qtype, difficulty) VALUES("
        ":question, :options, :correct_answer, :explanation, :category,"
        " :image_path, :source, :context, :qtype, :difficulty)",
        [{**it, "options": json.dumps(it["options"], ensure_ascii=False)} for it in items])
    con.commit()
    con.close()
    print("deleted old:", deleted, "inserted:", len(items))
    from collections import Counter
    print(Counter(it["qtype"] for it in items))


if __name__ == "__main__":
    main()
