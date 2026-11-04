# -*- coding: utf-8 -*-
"""答案配对强化版：单选/完形/阅读 多种格式。"""
import re

def parse_choice_answers(txt: str) -> dict:
    res = {}
    # 1) N、【答案】X   /   N、[答案] X  /  N. 答案：X
    for m in re.finditer(r"(\d{1,2})\s*[．.、]\s*(?:【答案】|\[答案\]|答案[:：])\s*([A-Da-d])", txt):
        res[int(m.group(1))] = m.group(2).upper()
    # 2) ①②③ 编号
    cn = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
    for i, ch in enumerate(cn, 1):
        m = re.search(re.escape(ch) + r"\s*([A-Da-d])\b", txt)
        if m:
            res[i] = m.group(1).upper()
    # 3) 行首 "N. X"（X 为单个字母）
    for m in re.finditer(r"^\s*(\d{1,2})\s*[．.、]\s*([A-Da-d])\b", txt, re.M):
        res.setdefault(int(m.group(1)), m.group(2).upper())
    return res

def parse_cloze_answers(txt: str) -> dict:
    """完形答案：完形填空标题后的连续单字母行（按顺序 1..N）。"""
    m = re.search(r"完形填空", txt)
    if not m:
        return {}
    seg = txt[m.end():]
    # 翻译/其他标题截断
    for stop in ("翻译", "参考译文"):
        k = seg.find(stop)
        if k > 0:
            seg = seg[:k]
    letters = []
    for ln in seg.splitlines():
        s = ln.strip()
        if re.match(r"^[A-Da-d]\b", s) and len(s) <= 1:
            letters.append(s.upper())
    return {i + 1: c for i, c in enumerate(letters[:40])}

def parse_reading_answers(txt: str, offset: int = 0) -> dict:
    """阅读答案：连续编号 N. X；若答案编号从 offset+1 开始则统一偏移。"""
    res = {}
    for m in re.finditer(r"^(\d{1,3})\s*[．.、]\s*([A-Da-d])\b", txt, re.M):
        res[int(m.group(1))] = m.group(2).upper()
    if not res:
        return {}
    # 若最小编号接近 offset+1（连续编号），平移
    lo = min(res)
    if offset and lo == offset + 1:
        return {k - offset: v for k, v in res.items()}
    return res


_SECTION_HEAD = re.compile(r"^(选择题|单项选择|词汇与语法|阅读(理解|题)?|完形填空|翻译|汉译英|英译中|英译汉|参考答案|参考译文)\s*$")

def extract_explanations_choice(txt):
    """单选答案+解析：N、【答案】X. 解析…（后续行到下一题/下一章节）。"""
    res = {}
    marker = re.compile(r"^(\d{1,2})\s*[．.、]\s*(?:【答案】|\[答案\]|答案[:：])\s*([A-Da-d])\s*([^\n]*)", re.M)
    ms = list(marker.finditer(txt))
    for i, m in enumerate(ms):
        no = int(m.group(1))
        exp = (m.group(3) or "").strip()
        seg = txt[m.end(): ms[i+1].start() if i+1 < len(ms) else len(txt)]
        lines = []
        for ln in seg.splitlines():
            s = ln.strip()
            if not s or _SECTION_HEAD.match(s):
                continue
            lines.append(s)
        full = " ".join([exp] + lines).strip()
        if full:
            res[no] = full
    return res

def extract_explanations_line(txt, marker_re, qtype):
    """完形/阅读：'X 解析…' 行 → {no: 解析}。marker_re 捕获编号和字母。"""
    res = {}
    for m in re.finditer(marker_re, txt, re.M):
        no = int(m.group(1))
        letter = m.group(2).upper()
        rest = (m.group(3) or "").strip()
        if rest:
            res[no] = letter + " " + rest
    return res


def extract_explanations_cloze(txt):
    """完形解析：完形标题后的 'X 解析…' 行按顺序编号。"""
    m = re.search(r"完形填空", txt)
    if not m:
        return {}
    seg = txt[m.end():]
    for stop in ("翻译", "参考译文", "阅读"):
        k = seg.find(stop)
        if k > 0:
            seg = seg[:k]
    res = {}
    no = 0
    for ln in seg.splitlines():
        s = ln.strip()
        mm = re.match(r"^([A-Da-d])\s+(.+)$", s)
        if mm:
            no += 1
            res[no] = mm.group(1).upper() + " " + mm.group(2).strip()
    return res
