# -*- coding: utf-8 -*-
p = r'backend/app/core/question_parser.py'
t = open(p, encoding='utf-8').read()

# 在 _split 返回前（out.append(item) 循环之后、return out 之前）不处理；
# 改为在 split_questions / split_questions_geo 顶层提取 context。
old = '''def split_questions(text: str) -> list[dict]:
    """整面卷子（纯文本）-> 多道题（逐行分段，抗 OCR 乱序/括号缺失/空括号题）。"""
    lines = [{"text": ln.strip()} for ln in (text or "").splitlines() if ln.strip()]
    return _split(lines)


def split_questions_geo(lines: list[dict]) -> list[dict]:
    """整面卷子（OCR 行，带 x/y/x1/y1/x2/y2 坐标）-> 多道题 + 每题的包围盒 bbox。

    bbox 用于“作业帮式”整页智能截图：把每一题的题干+选项区域从整图里裁出来，
    每道题一张题图，不再 12 题共用一张大图。
    """
    return _split(lines)'''
new = '''def split_questions(text: str) -> list[dict]:
    """整面卷子（纯文本）-> 多道题（逐行分段，抗 OCR 乱序/括号缺失/空括号题）。
    若开头存在共享材料（阅读/完形原文），提取为 context 挂在返回结果的每道题上。"""
    lines = [{"text": ln.strip()} for ln in (text or "").splitlines() if ln.strip()]
    out = _split(lines)
    ctx = _extract_context([ln["text"] for ln in lines])
    if ctx:
        for it in out:
            it["context"] = ctx
    return out


def split_questions_geo(lines: list[dict]) -> list[dict]:
    """整面卷子（OCR 行，带 x/y/x1/y1/x2/y2 坐标）-> 多道题 + 每题的包围盒 bbox。

    bbox 用于“作业帮式”整页智能截图：把每一题的题干+选项区域从整图里裁出来，
    每道题一张题图，不再 12 题共用一张大图。
    """
    out = _split(lines)
    ctx = _extract_context([(ln.get("text") or "").strip() for ln in (lines or []) if (ln.get("text") or "").strip()])
    if ctx:
        for it in out:
            it["context"] = ctx
    return out


def _extract_context(lines: list[str]) -> str:
    """提取拍照整页中的“大题干/共享材料”：
    - 若第一道题号前有 >=2 行的英文/中文段落（非题号/选项行），视为材料；
    - 材料通常以完整句子开头，含多个词。
    返回材料文本（保留换行），没有则返回空串。
    """
    if not lines:
        return ""
    # 找第一道题号行的位置（题干行）
    first_q_idx = None
    for i, ln in enumerate(lines):
        if QSTART_RE.match(ln):
            first_q_idx = i
            break
    if first_q_idx is None or first_q_idx < 2:
        return ""
    # 材料 = 第一个题号之前的内容，过滤选项行/作答标记行/页码
    ctx_lines = []
    for ln in lines[:first_q_idx]:
        s = ln.strip()
        if not s:
            continue
        if re.match(r"^" + OPT_SEP, s):          # 选项行（A. xxx）
            continue
        if re.match(r"^[\(（]?[A-D][\)）]?$", s): # 作答标记
            continue
        if re.match(r"^\d{1,3}$", s):            # 页码
            continue
        # 短残片不要（<3 字符且非英文词）
        if len(s) < 3:
            continue
        ctx_lines.append(s)
    ctx = " ".join(ctx_lines).strip()
    if len(ctx) < 20:
        return ""
    return ctx'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('parser patched')
