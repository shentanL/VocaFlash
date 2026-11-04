# -*- coding: utf-8 -*-
"""解析专升本英语真题（新东方在线）→ exam_bank.json（自动登记多套）。

题型:
  1. vocabulary 词汇单选: Directions(...incomplete sentences...) + 题干 + A-D + 答案
  2. cloze 完形: 选项区(A-L) + passage(含_N_) + 答案 1.【K】
  3. reading 阅读: Passage + 题干 + 选项 + 答案 N.选X.

答案格式支持:
  - '11.选A. 12.选D.'（逐题）
  - '1.【K】 2.【D】'（完形）
  - '1-5 DCACC 6-10 AACBA'（吉林批量）
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp" / "exams2"
OUT = BASE.parent / "app" / "data"

PROVINCES = ["山东", "吉林", "北京", "河北", "江西", "山西", "湖北", "湖南", "河南",
             "贵州", "四川", "陕西", "天津", "安徽", "重庆", "广东", "江苏", "浙江"]


def to_lines(path: Path) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
                .replace("&gt;", ">").replace("&#39;", "'"))
    return [l.strip() for l in text.split("\n") if l.strip()]


def extract_meta(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    title = (re.search(r"<title>([^<]+)</title>", raw) or [None, path.stem])[1]
    year = re.search(r"(20\d{2})", title)
    prov = next((p for p in PROVINCES if p in title), "全国")
    return {"source": path.stem, "year": int(year.group(1)) if year else 0,
            "province": prov, "title": title.strip()[:60]}


def parse_answers(lines: list[str], start: int) -> dict[int, str]:
    """答案区三种格式统一解析。"""
    answers: dict[int, str] = {}
    for l in lines[start:]:
        # 逐题: '1.【K】' / '11.选A.' / '21.【答案精解】A' / '1.【答案】E' / '1.【解析】J。'
        for m in re.finditer(r"(\d{1,3})\s*[\.、．]?\s*【?\s*(?:选|答案精解|答案|解析)?\s*】?\s*([A-L])", l):
            answers[int(m.group(1))] = m.group(2)
        # 批量: '1-5 DCACC 6-10 AACBA'
        for m in re.finditer(r"(\d{1,3})\s*-\s*(\d{1,3})\s+([A-D]{3,5})", l):
            start_no, end_no, letters = int(m.group(1)), int(m.group(2)), m.group(3)
            for i, ch in enumerate(letters):
                answers[start_no + i] = ch
    return answers


def find_answer_start(lines: list[str]) -> int | None:
    """答案区起始：参考答案标记 / 答案及解析 / 批量答案行(1-5 DCACC)。"""
    for i, l in enumerate(lines):
        if re.search(r"参考答案|答案及解析|答案解析", l):
            return i
    for i, l in enumerate(lines):
        if re.search(r"\d{1,3}\s*-\s*\d{1,3}\s+[A-D]{3,5}", l) and i > 100:
            return i
    return None


def split_options(line: str, strict: bool = True) -> list[tuple[str, str]]:
    """同行多选项: 'A.an instinct for survival　　B.an approach to growing fruits'
    strict=True 要求标点（阅读/完形，避免误伤 passage 行）;
    strict=False 额外支持 'A None' 无标点（词汇单选区）。"""
    segs = re.split(r"(?=[A-L][)\.．、])", line)
    if not strict:
        segs = re.split(r"(?=[A-L](?:[)\.．、]|\s))", line)
    out = []
    for seg in segs:
        m = re.match(r"^([A-L])(?:[)\.．、]|\s)\s*(.+)$", seg)
        if m and m.group(2).strip() and len(m.group(2).strip()) > 1:
            out.append((m.group(1), m.group(2).strip()))
    return out


def parse_choice_block(lines: list[str], start: int, end: int,
                       answers: dict[int, str], strict: bool = True) -> list[dict]:
    questions: list[dict] = []
    cur: dict | None = None
    for l in lines[start:end]:
        m_q = re.match(r"^(\d{1,3})[\.、．]\s*(.+)$", l)
        opts = split_options(l, strict)
        if m_q and not opts:
            if cur and len(cur["options"]) >= 2:
                questions.append(cur)
            cur = {"no": int(m_q.group(1)), "question": m_q.group(2), "options": {}, "answer": None}
        elif opts and cur:
            for k, v in opts:
                cur["options"][k] = v
    if cur and len(cur["options"]) >= 2:
        questions.append(cur)
    for q in questions:
        ans = answers.get(q["no"])
        q["answer"] = ans if (ans and ans in q["options"]) else None
    return [q for q in questions if len(q["options"]) >= 2]


def parse_file(path: Path) -> dict:
    lines = to_lines(path)
    meta = extract_meta(path)
    sections = []
    ans_idx = find_answer_start(lines)
    answers = parse_answers(lines, ans_idx) if ans_idx is not None else {}
    boundary = ans_idx if ans_idx is not None else len(lines)

    i = 0
    while i < boundary:
        l = lines[i]
        # 词汇单选
        if re.search(r"incomplete sentences|ncomplete sentences|Vocabulary|For each sentence", l, re.I):
            j = i + 1
            while j < boundary and not re.match(r"^(Part|Section)", lines[j]):
                j += 1
            questions = parse_choice_block(lines, i, j, answers, strict=False)
            if questions:
                sections.append({"type": "vocabulary", "title": l[:50], "passage": "",
                                 "questions": questions})
            i = j
            continue
        # 完形
        if re.search(r"Cloze", l):
            opts: list[dict] = []
            j = i + 1
            while j < boundary and not split_options(lines[j]) and not re.match(r"^[A-L][)\.]", lines[j]):
                j += 1
            while j < boundary:
                found = split_options(lines[j])
                if not found and not re.match(r"^[A-L][)\.]", lines[j]):
                    break
                for k, v in found:
                    opts.append({"key": k, "text": v})
                j += 1
            k = j
            while k < boundary and not re.match(r"^(Part|Section)", lines[k]):
                k += 1
            passage = " ".join(lines[j:k])
            blank_nos = sorted({int(n) for n in re.findall(r"_(\d+)_", passage)})
            if opts and blank_nos:
                sections.append({
                    "type": "cloze", "title": l[:50], "options": opts, "passage": passage,
                    "questions": [{"no": n, "answer": answers.get(n)} for n in blank_nos],
                })
                i = k
                continue
            i += 1
            continue
        # 阅读
        if re.search(r"Reading", l) or re.match(r"^Passage\s+[A-Z]", l):
            j = i + 1
            while j < boundary and not re.match(r"^(Part|Section)", lines[j]):
                j += 1
            questions = parse_choice_block(lines, i, j, answers)
            if questions:
                sections.append({"type": "reading", "title": l[:50], "passage": "",
                                 "questions": questions})
            i = j
            continue
        i += 1
    return {**meta, "sections": sections}


def main():
    bank = []
    for path in sorted(TMP.glob("*.html")):
        if path.stat().st_size < 20000:
            print(f"{path.stem}: 跳过(文件过小)")
            continue
        try:
            exam = parse_file(path)
        except Exception as e:
            print(f"{path.stem}: 解析失败 {e}")
            continue
        q_total = sum(len(s["questions"]) for s in exam["sections"])
        answered = sum(1 for s in exam["sections"] for q in s["questions"] if q.get("answer"))
        if q_total == 0:
            print(f"{path.stem}: 0 题(跳过) {exam['title'][:40]}")
            continue
        print(f"{path.stem}: {len(exam['sections'])} 节 {q_total} 题 | 带答案 {answered}")
        bank.append(exam)
    target = OUT / "exam_bank.json"
    target.write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    total_q = sum(sum(len(s["questions"]) for s in e["sections"]) for e in bank)
    print(f"-> {target.name}: {len(bank)} 套真题, {total_q} 题")


if __name__ == "__main__":
    main()
