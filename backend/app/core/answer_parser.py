# -*- coding: utf-8 -*-
"""答案解析文档：从「答案.docx」提取有序答案列表（与作业题顺序一一对应）。"""
import re

# 选择题：`1、[答案] D. considered`
_ANS_NUM_RE = re.compile(r"^(\d{1,3})[、.\uff0e]\s*[\[【]?\s*答案\s*[\]】]?\s*[:\uff1a]?\s*([A-Da-d])\b")
# 阅读题：`11. B 细节理解题。...`
_ANS_READ_RE = re.compile(r"^(\d{1,3})[、.\uff0e]\s*([A-Da-d])\b")
# 完形：`C 考查形容词。...`（无题号，顺序对应空格）
_ANS_CLOZE_RE = re.compile(r"^([A-Da-d])\s+(考查|细节|主旨|词义|推断|判断|解析|此处|由|根据|句意|通读|写作|表达|结构|语境|逻辑)")

def parse_answers(text: str) -> list[dict]:
    """答案解析文档提取有序答案列表。

    兼容格式：选择题（编号+[答案]）、阅读题（编号+字母）、完形（段落首字母）。
    返回 [{no, answer, explanation}]，answer 为大写字母。
    """
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    entries: list[dict] = []
    cur = None
    _SEC_HEAD = re.compile(r"^(\d+[、.．]?\s*)?(选择题|阅读题|完形填空|翻译|写作|Passage\s*\d*|【[^】]+】|四、|五、)")
    for ln in lines:
        if _SEC_HEAD.match(ln) and not _ANS_NUM_RE.match(ln) and not _ANS_READ_RE.match(ln) and not _ANS_CLOZE_RE.match(ln):
            if cur:
                entries.append(cur)
                cur = None
            continue
        m = _ANS_NUM_RE.match(ln)
        if m:
            if cur:
                entries.append(cur)
            cur = {"no": int(m.group(1)), "answer": m.group(2).upper(), "expl": [ln]}
            continue
        m = _ANS_READ_RE.match(ln)
        if m:
            if cur:
                entries.append(cur)
            cur = {"no": int(m.group(1)), "answer": m.group(2).upper(), "expl": [ln]}
            continue
        m = _ANS_CLOZE_RE.match(ln)
        if m:
            if cur:
                entries.append(cur)
            cur = {"no": None, "answer": m.group(1).upper(), "expl": [ln]}
            continue
        if cur:
            cur["expl"].append(ln)
    if cur:
        entries.append(cur)
    out = []
    for e in entries:
        expl = " ".join(e["expl"]).strip()
        expl = _ANS_NUM_RE.sub("", expl)
        expl = re.sub(r"^\d{1,3}[、.\uff0e]\s*[A-Da-d]\b\s*", "", expl)
        expl = re.sub(r"^[\s.．、:：,,—-]+", "", expl).strip()
        out.append({"no": e["no"], "answer": e["answer"], "explanation": expl})
    return out


# ---------- 把答案文档的长解析压缩成 ADHD 友好的一两句。 ----------
_CUT_MARKERS = [
    "【全文翻译】",
    "【参考译文】",
    "【试题解析】",
    "【主旨解读】",
    "【语篇解读】",
    "选择题",
    "阅读题",
    "完形填空",
    "完形",
    "翻译（中译英）",
    "翻译（英译中）",
    "翻译",
    "四、",
    "五、",
    "Passage ",
]

def simplify_explanation(raw: str, answer_letter: str = "") -> str:
    """把答案文档的长解析压缩成 ADHD 友好的一两句。"""
    if not raw:
        return ""
    t = raw
    # 截断后续小节/补充内容
    for m in _CUT_MARKERS:
        i = t.find(m)
        if i > 0:
            t = t[:i]
    i = t.find("[注意]")
    if i >= 0:
        t = t[:i]
    t = t.replace("[注释]", "。")
    t = re.sub(r"^[\s.、．:：,—-]*[A-Za-z]+[\s,;:]?", "", t)
    t = re.sub(r"\s+", " ", t).strip(" .、。．:：,，")
    t = t.lstrip("。.、．:：;；,， ")
    parts = [pp for pp in re.split(r"(?<=[。！？.!])", t) if pp.strip()]
    t = "".join(parts[:2]).strip()
    if len(t) > 150:
        cut = t[:150]
        t = cut.rsplit("。", 1)[0] + "。" if "。" in cut else cut + "…"
    if answer_letter and t and not t.startswith("选"):
        t = "选 " + answer_letter + "：" + t
    return t.strip()
