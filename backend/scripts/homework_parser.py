# -*- coding: utf-8 -*-
"""26暑假每周作业 专用解析器：按章节切分 + 题型解析 + 答案配对。"""
import re, os

# ---------- 章节识别 ----------
SEC_RE = re.compile(r"^(选择|单项选择|词汇|阅读理解|仔细阅读|完形填空|翻译|汉译英|英译汉)", re.M)

def split_sections(txt: str) -> list:
    """按中文章节标题切分（兼容 一、选择题 等序号标题），返回 [(section_name, body)]。"""
    _SECTIONS = ("选择题", "单项选择", "词汇", "语法", "词汇与语法",
                 "阅读理解", "仔细阅读", "阅读", "完形填空", "十五选十", "七选五",
                 "翻译", "汉译英", "英译汉", "英译中")
    def clean(s):
        s = s.strip().lstrip("一二三四五六七八九十").lstrip("、.． )）0123456789、")
        s = re.sub(r"[（(].*$", "", s).strip()
        if s.lower().startswith("reading"):
            return "阅读理解"
        if s in _SECTIONS:
            return s
        if "阅读" in s:
            return "阅读理解"
        if "选择" in s:
            return "选择题"
        if "完形" in s:
            return "完形填空"
        if "翻译" in s or "汉译" in s or "英译" in s:
            return "翻译"
        return ""
    lines = txt.splitlines()
    sections = []
    cur = None
    buf = []
    for ln in lines:
        s = ln.strip()
        name = ""
        if re.fullmatch(r"[一二三四五六七八九十]+、[^\s]{2,10}", s):
            name = clean(s)
        elif len(s) <= 10 and s in _SECTIONS:
            name = s
        elif len(s) <= 12 and re.match(r"^[A-Za-z ]+$", s) and s.lower().startswith(("reading", "translation", "cloze", "choice", "part")):
            name = clean(s)
        if name:
            if cur is not None:
                sections.append((cur, buf))
            cur = name
            buf = []
            continue
        if cur is None:
            cur = "选择题"
        buf.append(ln)
    if cur is not None:
        sections.append((cur, buf))
    return sections

# ---------- 单选/完形：题号 + A-D 选项 ----------
def _split_opts_line(s: str) -> dict:
    """拆选项行（容忍 C practically 这种缺失点号）：A~D 标记 + 文本。"""
    s = s.strip()
    pos = list(re.finditer(r"(?:(?<=^)|(?<=\s))([A-D])\s*[.、)．]?\s*(?=[^A-D]|$)", s))
    if not pos:
        return {}
    out = {}
    for i, m in enumerate(pos):
        letter = m.group(1)
        start = m.end()
        end = pos[i + 1].start() if i + 1 < len(pos) else len(s)
        text = s[start:end].strip(" .、)．")
        if text:
            out[letter] = text
    return out

def parse_choice(body: str) -> list:
    """解析 选择题/完形 题目：题号 + 题干 + A-D 选项（兼容单行/多行选项）。"""
    items = []
    lines = body.splitlines()
    i = 0
    n = len(lines)
    cur = None
    while i < n:
        ln = lines[i].strip()
        m = re.match(r"^(\d{1,2})\s*[．.)、]\s*(.+)$", ln)
        if m:
            if cur and cur["options"]:
                items.append(cur)
            cur = {"no": int(m.group(1)), "question": m.group(2).strip(), "options": {}}
            i += 1
            # 收集选项：可能单行全包（A.x B.y C.z D.w），也可能每个选项一行
            while i < n:
                ol = lines[i].strip()
                om = re.match(r"^[A-D]\s*[.、)．]", ol)
                if om:
                    cur["options"].update(_split_opts_line(ol))
                elif re.match(r"^(\d{1,2})\s*[．.)、]", ol):
                    break
                else:
                    break
                i += 1
            continue
        i += 1
    if cur and cur["options"]:
        items.append(cur)
    return items

# ---------- 阅读：Passage + 段落 + 题目 ----------
def parse_reading(body: str) -> list:
    """解析阅读理解：返回 [{passage, context, questions:[{no, question, options}]}]。"""
    items = []
    lines = body.splitlines()
    cur = None
    for ln in lines:
        s = ln.strip()
        m = re.match(r"Passage\s*(\d+)", s)
        if m:
            if cur and cur["questions"]:
                items.append(cur)
            cur = {"passage": int(m.group(1)), "context": "", "questions": []}
            continue
        if cur is None:
            continue
        qm = re.match(r"^(\d{1,2})\s*[．.)、]\s*(.+)$", s)
        if qm and not s.startswith(("A.", "B.", "C.", "D.")):
            cur["questions"].append({"no": int(qm.group(1)), "question": qm.group(2).strip(), "options": {}})
            continue
        om = re.match(r"^[A-D]\s*[.、)．]", s)
        if om and cur["questions"]:
            cur["questions"][-1]["options"].update(_split_opts_line(s))
            continue
        # 段落正文 → context
        if cur["questions"]:
            continue
        cur["context"] = (cur["context"] + " " + s).strip()
    if cur and cur["questions"]:
        items.append(cur)
    return items

# ---------- 翻译：编号句子 ----------
def parse_translation(body: str) -> list:
    items = []
    for m in re.finditer(r"^(\d{1,2})\s*[．.)、]\s*(.+)$", body, re.M):
        items.append({"no": int(m.group(1)), "question": m.group(2).strip()})
    return items

# ---------- 答案配对 ----------
def parse_choice_answers(txt: str) -> dict:
    res = {}
    for m in re.finditer(r"(\d{1,2})\s*[．.]\s*【答案】\s*([A-Da-d])", txt):
        res[int(m.group(1))] = m.group(2).upper()
    cn = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
    for i, ch in enumerate(cn, 1):
        m = re.search(re.escape(ch) + r"\s*([A-Da-d])\b", txt)
        if m:
            res[i] = m.group(1).upper()
    for m in re.finditer(r"^\s*(\d{1,2})\s*[．.)、]\s*([A-Da-d])\b", txt, re.M):
        res.setdefault(int(m.group(1)), m.group(2).upper())
    return res

def parse_reading_answers(txt: str) -> dict:
    result = {}
    cur = None
    for line in txt.splitlines():
        s = line.strip()
        m = re.match(r"Passage\s*(\d+)", s)
        if m:
            cur = int(m.group(1)); result.setdefault(cur, {}); continue
        if cur is None:
            continue
        m3 = re.match(r"^(\d{1,2})\s*[．.)、]?\s*([A-Da-d])\b", s)
        if m3:
            result[cur][int(m3.group(1))] = m3.group(2).upper()
    return result

if __name__ == "__main__":
    import sys, json
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from app.core.doc_reader import extract_text
    path = sys.argv[1] if len(sys.argv) > 1 else r"D:\26暑假作业和答案(1)\26暑假作业和答案\26暑假每周作业\Week 1\Day 1.docx"
    txt = extract_text(path, open(path, "rb").read())
    secs = split_sections(txt)
    for name, body in secs:
        print("=== SECTION:", name, "len", len(body))
        if name in ("选择题", "单项选择", "词汇", "语法", "词汇与语法"):
            items = parse_choice("\n".join(body))
            print("  choice items:", len(items), "first:", items[0]["question"][:50] if items else "-")
        elif "阅读" in name:
            items = parse_reading("\n".join(body))
            print("  reading passages:", len(items))
            if items:
                print("    P", items[0]["passage"], "ctx:", items[0]["context"][:40], "qs:", len(items[0]["questions"]))
        elif "翻译" in name or "汉译" in name or "英译" in name:
            items = parse_translation("\n".join(body))
            print("  translation items:", len(items))
