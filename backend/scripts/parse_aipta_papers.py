# -*- coding: utf-8 -*-
"""解析 aipta.com 浙江专升本英语真题文本 -> 结构化 sections(无答案或带内嵌答案)
用法: python parse_aipta_papers.py <year> [--out out.json]
输出结构对齐 backend/app/data/exam_bank.json
"""
import re, sys, io, json

def read_txt(year):
    return open(rf'research/aipta_{year}.txt', encoding='utf-8').read()

def split_sections(text):
    """按 Part/Section 标记切分"""
    # 找主要分界
    marks = [
        ('p1', r'Part\s*Ⅰ\s*Reading Comprehension'),
        ('f2', r'Format\s*Ⅱ'),
        ('banked', r'Section B Banked Cloze'),
        ('p2', r'Part\s*Ⅱ\s*Integrated Testing'),
        ('saq', r'Section B Short Answer Questions'),
        ('p3', r'Part\s*Ⅲ\s*Translation'),
        ('p4', r'Part\s*Ⅳ\s*Writing'),
    ]
    spans = []
    for name, pat in marks:
        m = re.search(pat, text)
        if m:
            spans.append((m.start(), name))
    spans.sort()
    out = {}
    for i, (pos, name) in enumerate(spans):
        end = spans[i+1][0] if i+1 < len(spans) else len(text)
        out[name] = text[pos:end]
    return out

def parse_passage_qs(seg):
    """解析 Passage 阅读选择题 -> (passages:list[dict], questions:list[dict])"""
    # 每个 passage 以段落开头，问题形如 "1、question A．xxx B．xxx"
    # 先按题号拆分问题
    q_pat = re.compile(r'(\d{1,2})、(.{0,400}?)(?=\n(\d{1,2})、|\Z)', re.S)
    return seg

if __name__ == '__main__':
    pass
