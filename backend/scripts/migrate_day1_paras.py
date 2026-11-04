# -*- coding: utf-8 -*-
"""迁移：用修复后的 docx 解析（首行缩进 + 段落保持）重建 Day 1.docx 自建题的大题干。

背景：旧解析把 Passage 1/2 的 3 段拆成 4 段（续行被拆出），完形 6 段被并成 1 段，
且首行缩进标记（\\u3000\\u3000）在 split_document 时被 strip 掉。
本脚本重新解析原始 Day 1.docx，按题号/题干映射回 custom_questions，只更新 context。
"""
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.core.doc_reader import docx_text
from app.core import question_parser

SRC_DOCX = Path(r"D:\26暑假作业和答案(1)\26暑假作业和答案\26暑假每周作业\Week 1\Day 1.docx")
DB = Path(__file__).resolve().parent.parent / "vocabflash.db"


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def main() -> None:
    if not SRC_DOCX.exists():
        print("SKIP: 找不到原始文档", SRC_DOCX)
        return
    data = SRC_DOCX.read_bytes()
    text = docx_text(data)
    qs = question_parser.split_document(text)

    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT id, question, qtype, context FROM custom_questions WHERE source LIKE '%Day 1%'")
    rows = list(cur.fetchall())

    # 索引：阅读题按规范化题干；完形按 "第 N 空"
    by_q = {}
    by_cloze = {}
    for r in rows:
        if r["qtype"] == "\u5b8c\u5f62\u586b\u7a7a":  # 完形填空
            m = re.match(r"^第\s*(\d+)\s*空$", r["question"] or "")
            if m:
                by_cloze[int(m.group(1))] = r["id"]
        else:
            by_q.setdefault(norm(r["question"]), r["id"])

    updated = 0
    skipped = 0
    for q in qs:
        ctx = q.get("context") or ""
        if not ctx or len(ctx) < 20:
            continue
        qn = q.get("question") or ""
        no = q.get("no")
        row_id = None
        if qn.startswith("第") and "\u7a7a" in qn and no is not None:
            row_id = by_cloze.get(no)
        elif no is not None and no >= 11:
            row_id = by_q.get(norm(qn))
        if row_id is None:
            skipped += 1
            print("NO-MATCH:", repr(qn[:40]), "no=", no)
            continue
        cur.execute("UPDATE custom_questions SET context=? WHERE id=?", (ctx, row_id))
        updated += 1

    # 同步错题本快照：按题干匹配到自建题，把旧的大题干替换为修复后的段落
    cur.execute("SELECT id, question, context FROM wrong_questions WHERE source_desc LIKE '%Day 1%'")
    wrong_rows = list(cur.fetchall())
    w_updated = 0
    for w in wrong_rows:
        wn = norm(w["question"])
        if not wn:
            continue
        # 完形题（第 N 空）用题号匹配；其它用题干匹配
        row_id = None
        m = re.match(r"^第\s*(\d+)\s*空$", w["question"] or "")
        if m:
            row_id = by_cloze.get(int(m.group(1)))
        else:
            row_id = by_q.get(wn)
        if row_id is None:
            continue
        cur.execute("SELECT context FROM custom_questions WHERE id=?", (row_id,))
        rw = cur.fetchone()
        if rw and rw["context"] and rw["context"] != w["context"]:
            cur.execute("UPDATE wrong_questions SET context=? WHERE id=?", (rw["context"], w["id"]))
            w_updated += 1
    print("wrong-questions refreshed:", w_updated)

    con.commit()
    # 校验
    cur.execute("SELECT id, qtype, context FROM custom_questions WHERE source LIKE '%Day 1%' AND context!='' ORDER BY id")
    rows2 = list(cur.fetchall())
    from collections import Counter
    cnt = Counter()
    for r in rows2:
        paras = (r["context"] or "").split("\n")
        ind = sum(1 for p in paras if p.startswith("\u3000"))
        cnt[(r["qtype"], len(paras), ind)] += 1
    con.close()
    print("updated:", updated, "skipped:", skipped)
    for k, v in sorted(cnt.items(), key=str):
        print("  qtype=%s paras=%d indented=%d -> %d 题" % (k[0], k[1], k[2], v))


if __name__ == "__main__":
    main()
