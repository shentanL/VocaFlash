# -*- coding: utf-8 -*-
"""26暑假每周作业 全量导入：章节解析 + 答案配对 + 去重 → homework_bank.json"""
import sys, os, re, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.core.doc_reader import extract_text
from scripts.homework_parser import split_sections, parse_choice, parse_reading, parse_translation
from scripts.hw_answers import (
    parse_choice_answers, parse_cloze_answers, parse_reading_answers,
    extract_explanations_choice, extract_explanations_line, extract_explanations_cloze,
)

HW = r"D:\26暑假作业和答案(1)\26暑假作业和答案\26暑假每周作业"
ANS = r"D:\26暑假作业和答案(1)\26暑假作业和答案\26暑假作业每周答案"
WEEK_ANS = {
    "Week 1": "Week 1 答案", "Week 2": "Week2答案", "Week 3": "Week 3 答案",
    "Week 4": "Week 4 答案", "Week 5": "Week 5 答案", "Week 6": "week6 作业答案",
    "Week7": "Week 7答案", "Week 8": "Week8答案", "Week 9": "Week 9 答案",
    "Week 10": "Week 10 答案",
}

def _day_num(name):
    """提取文件名中的「天」编号（只取文件名里的数字，忽略 Week N 的周号）。"""
    base = re.sub(r"(?i)Week\s*\d+", "", name)
    m = re.search(r"Day\s*(\d+)", base)
    if m:
        return int(m.group(1))
    nums = [int(x) for x in re.findall(r"\d+", base)]
    return nums[0] if nums else None

def find_answer_file(week_ans_dir, day_key):
    """按「天」编号精确配对答案文件（防止 Week 1 的 1 误配到别的天）。"""
    if not os.path.isdir(week_ans_dir):
        return None
    target = _day_num(day_key)
    if target is None:
        return None
    for f in os.listdir(week_ans_dir):
        if not f.lower().endswith((".docx", ".doc")):
            continue
        if _day_num(f) == target:
            return os.path.join(week_ans_dir, f)
    return None

def parse_cloze(body):
    """完形填空：先取文章（选项行之前），再按选项行顺序编号 1..N。"""
    lines = body.splitlines()
    passage = []
    items = []
    no = 0
    for ln in lines:
        s = ln.strip()
        if re.match(r"^A\.\s", s):
            no += 1
            opts = {}
            for m in re.finditer(r"([A-D])\.\s*([^A-D.]+?)(?=\s*[A-D]\.|$)", s):
                opts[m.group(1)] = m.group(2).strip()
            if len(opts) < 2:
                parts = re.split(r"\s+([A-D])\.\s*", s)
                opts = {}
                for j in range(1, len(parts), 2):
                    opts[parts[j]] = parts[j+1].strip()
            items.append({"no": no, "question": "", "options": opts})
        elif not s:
            continue
        elif not items:
            passage.append(s)
    ctx = " ".join(passage).strip()
    for it in items:
        it["context"] = ctx
    return items

bank = []
stats = {"weeks": 0, "days": 0, "files_ok": 0, "choice": 0, "cloze": 0, "reading_p": 0, "reading_q": 0, "trans": 0, "ans_choice": 0, "ans_cloze": 0, "ans_reading": 0}
seen = set()

for week in sorted(os.listdir(HW), key=lambda x: (int(re.search(r"\d+", x).group(0)) if re.search(r"\d+", x) else 99)):
    week_dir = os.path.join(HW, week)
    if not os.path.isdir(week_dir) or week.startswith("."):
        continue
    stats["weeks"] += 1
    ans_dir = os.path.join(ANS, WEEK_ANS.get(week, week))
    for f in sorted(os.listdir(week_dir)):
        if not f.lower().endswith((".docx", ".pdf")):
            continue
        stats["days"] += 1
        day_key = re.sub(r"(?i)\.(docx|pdf)$", "", f)
        src = "26暑假每周作业·" + week + "·" + day_key
        try:
            txt = extract_text(f, open(os.path.join(week_dir, f), "rb").read())
            ans_txt = ""
            af = find_answer_file(ans_dir, day_key)
            if af and af.lower().endswith(".docx"):
                try:
                    ans_txt = extract_text(af, open(af, "rb").read())
                except Exception:
                    ans_txt = ""
            choice_ans = parse_choice_answers(ans_txt)
            cloze_ans = parse_cloze_answers(ans_txt)
            # 阅读答案连续编号：从 单选数+1 开始
            secs = split_sections(txt)
            choice_n = sum(len(parse_choice("\n".join(b))) for n, b in secs if n in ("选择题", "单项选择", "词汇", "语法", "词汇与语法"))
            read_ans = parse_reading_answers(ans_txt, offset=choice_n)
            exp_choice = extract_explanations_choice(ans_txt)
            exp_cloze = extract_explanations_cloze(ans_txt) if ans_txt else {}
            exp_read = extract_explanations_line(ans_txt, r"^(\d{1,3})\s*[．.、]\s*([A-Da-d])\s*(.+)$", "reading")
            if choice_n and exp_read:
                lo = min(exp_read)
                if lo == choice_n + 1:
                    exp_read = {k - choice_n: v for k, v in exp_read.items()}
            for name, body in secs:
                body_s = "\n".join(body)
                if name in ("选择题", "单项选择", "词汇", "语法", "词汇与语法"):
                    for it in parse_choice(body_s):
                        if not it["question"] or len(it["question"]) < 8 or re.match(r"^[A-D]\.\s", it["question"]): continue
                        if set(it["options"].keys()) != {"A", "B", "C", "D"}: continue   # 只收 4 选项齐全的可靠题
                        qk = (it["question"], tuple(sorted(it["options"].items())))
                        if qk in seen: continue
                        seen.add(qk)
                        a = choice_ans.get(it["no"], "")
                        if a: stats["ans_choice"] += 1
                        bank.append({"source": src, "qtype": "choice", "question": it["question"], "options": it["options"], "answer": a, "category": "暑假作业·单选", "explanation": exp_choice.get(it["no"], "")})
                        stats["choice"] += 1
                elif "阅读" in name:
                    gno = 0
                    for pg in parse_reading(body_s):
                        for q in pg.get("questions", []):
                            gno += 1  # 跨篇连续编号（答案文件按连续编号）
                            qk = (q["question"], tuple(sorted(q["options"].items())))
                            if qk in seen: continue
                            seen.add(qk)
                            a = read_ans.get(gno, "") or read_ans.get(q["no"], "")
                            if a: stats["ans_reading"] += 1
                            bank.append({"source": src, "qtype": "reading", "question": q["question"], "options": q["options"], "answer": a, "category": "暑假作业·阅读", "context": pg.get("context", ""), "explanation": exp_read.get(gno, "")})
                            stats["reading_q"] += 1
                        stats["reading_p"] += 1
                elif "完形" in name:
                    for it in parse_cloze(body_s):
                        qk = (it["no"], tuple(sorted(it["options"].items())))
                        if qk in seen: continue
                        seen.add(qk)
                        a = cloze_ans.get(it["no"], "") or choice_ans.get(it["no"], "")
                        if a: stats["ans_cloze"] += 1
                        bank.append({"source": src, "qtype": "cloze", "question": "第 " + str(it["no"]) + " 空", "options": it["options"], "answer": a, "category": "暑假作业·完形", "context": it.get("context", ""), "explanation": exp_cloze.get(it["no"], "")})
                        stats["cloze"] += 1
                elif "翻译" in name or "汉译" in name or "英译" in name:
                    for it in parse_translation(body_s):
                        bank.append({"source": src, "qtype": "translation", "question": it["question"], "options": {}, "answer": "", "category": "暑假作业·翻译"})
                        stats["trans"] += 1
            stats["files_ok"] += 1
        except Exception as e:
            print("FAIL", week, f, repr(e))

json.dump({"stats": stats, "questions": bank}, open("homework_bank.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("STATS:", json.dumps(stats, ensure_ascii=False))
