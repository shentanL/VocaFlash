# -*- coding: utf-8 -*-
"""解析 52jingsai 专升本/专四词汇语法练习系列 → app/data/grammar_bank.json。

源文件（GBK html，scripts/tmp/）:
  52js_17585.html 语法模拟练习20题（附答案解析）
  52js_17759.html 专四词汇语法练习（附答案解析）
  52js_17891.html 专四词汇语法练习4（附答案解析）
  52js_17623.html 专四语法时态语态专项（附答案解析）

答案格式支持:
  - 批量 '1-5 CDACA 6-10 AACBA'（容忍空格/全角字母）
  - 逐题 'N. 选X ①解析' / '答案：X' / '【答案】X' / 'N.【答案精解】X'
输出: {source, questions: [{no, question, options{A-D}, answer, category, translation, explanation}]}
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp"
OUT = BASE.parent / "app" / "data"

FILES = ["52js_17585.html", "52js_17759.html", "52js_17891.html", "52js_17623.html"]

_FULL = str.maketrans("ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ",
                      "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")


def to_lines(path: Path) -> list[str]:
    raw = path.read_bytes().decode("gbk", errors="replace")
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
                .replace("&gt;", ">").replace("&#39;", "'"))
    return [l.translate(_FULL).strip() for l in text.split("\n") if l.strip()]


def split_opts(line: str) -> list[tuple[str, str]]:
    segs = re.split(r"(?=[A-D](?:[)\.．、]|\s))", line)
    out = []
    for seg in segs:
        m = re.match(r"^([A-D])(?:[)\.．、]|\s)\s*(.+)$", seg)
        if m and m.group(2).strip() and len(m.group(2).strip()) > 1:
            out.append((m.group(1), m.group(2).strip()))
    return out


def parse_questions(lines: list[str]) -> list[dict]:
    questions: list[dict] = []
    cur: dict | None = None
    for l in lines:
        m_q = re.match(r"^(\d{1,2})[\.、．]\s*(.+)$", l)
        opts = split_opts(l)
        # 排除答案区的解析行（'1. 选D① see to...'）
        if m_q and re.match(r"^\d{1,2}[\.、．]\s*选[A-D]", l):
            continue
        if m_q and not opts and len(m_q.group(2)) > 8:
            if cur and len(cur["options"]) >= 2:
                questions.append(cur)
            cur = {"no": int(m_q.group(1)), "question": m_q.group(2), "options": {}}
        elif opts and cur:
            for k, v in opts:
                cur["options"][k] = v
    if cur and len(cur["options"]) >= 2:
        questions.append(cur)
    return questions


def parse_answer_info(lines: list[str]) -> dict[int, dict]:
    """批量答案 + 逐题答案 + 解析 + 考点分类/译文（块式提取）。"""
    answers: dict[int, str] = {}
    explain: dict[int, str] = {}
    category: dict[int, str] = {}
    translation: dict[int, str] = {}
    # 批量: '1-5 CDACA 6-10 AACBA' / '1-5 D B B C B  6-10 C B DＡC'
    for l in lines:
        for m in re.finditer(r"(\d{1,2})\s*-\s*(\d{1,2})\s+([A-D\sＡ-Ｄ]{3,10})", l):
            letters = re.sub(r"\s", "", m.group(3)).upper()
            start_no, end_no = int(m.group(1)), int(m.group(2))
            if len(letters) == end_no - start_no + 1:
                for i, ch in enumerate(letters):
                    answers[start_no + i] = ch
    # 逐题: 'N. 选X ①解析'（解析文本到行尾）
    for l in lines:
        for m in re.finditer(r"(\d{1,2})\s*[\.、．]?\s*选\s*([A-D])\s*[①]", l):
            answers[int(m.group(1))] = m.group(2)
            explain[int(m.group(1))] = l[m.end():][:400]
        for m in re.finditer(r"(\d{1,2})\s*[\.、．]?\s*(?:【答案精解】|【答案】|【解析】)\s*([A-D])", l):
            answers[int(m.group(1))] = m.group(2)
    # 块式字段: 'N.【答案】X' 之后的 【译文】/【试题分析】/【详细解答】（17585 格式）
    whole = "\n".join(lines)
    marks = [(m.start(), int(m.group(1)), m.group(2))
             for m in re.finditer(r"(\d{1,2})\s*[\.、．]?\s*(?:【答案精解】|【答案】|【解析】)\s*([A-D])", whole)]
    for idx, (pos, no, ans) in enumerate(marks):
        end = marks[idx + 1][0] if idx + 1 < len(marks) else len(whole)
        chunk = whole[pos:end]
        t = re.search(r"【译文】\s*([^【]*)", chunk)
        c = re.search(r"【试题分析】\s*([^【]*)", chunk)
        e = re.search(r"【详细解答】\s*([^【]*)", chunk)
        if t:
            translation[no] = t.group(1).strip()
        if c:
            category[no] = c.group(1).strip()
        if e:
            explain[no] = e.group(1).strip()
    return {"answers": answers, "explain": explain,
            "category": category, "translation": translation}


def main():
    all_q: list[dict] = []
    for fn in FILES:
        path = TMP / fn
        if not path.exists():
            print(f"{fn}: 缺失")
            continue
        lines = to_lines(path)
        questions = parse_questions(lines)
        info = parse_answer_info(lines)
        merged = []
        for q in questions:
            ans = info["answers"].get(q["no"])
            merged.append({"no": q["no"], "question": q["question"], "options": q["options"],
                           "answer": ans, "category": info["category"].get(q["no"], ""),
                           "translation": info["translation"].get(q["no"], ""),
                           "explanation": info["explain"].get(q["no"], "")})
        n_ans = sum(1 for q in merged if q["answer"])
        print(f"{fn}: {len(merged)} 题 | 带答案 {n_ans}")
        all_q.extend(merged)
    # 题号冲突处理：跨文件 no 重排
    for idx, q in enumerate(all_q, start=1):
        q["no"] = idx
    target = OUT / "grammar_bank.json"
    target.write_text(json.dumps(
        {"source": "52jingsai 专升本/专四词汇语法练习系列(含解析)", "questions": all_q},
        ensure_ascii=False, indent=1), encoding="utf-8")
    n_ans = sum(1 for q in all_q if q["answer"])
    n_exp = sum(1 for q in all_q if q["explanation"])
    print(f"-> {target.name}: {len(all_q)} 题 | 带答案 {n_ans} | 带解析 {n_exp}")
    if all_q:
        q0 = all_q[0]
        print("样例:", q0["question"][:40], "|", list(q0["options"].values())[:2], "| 答案", q0["answer"])


if __name__ == "__main__":
    main()
