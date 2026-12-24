# -*- coding: utf-8 -*-
"""语法练习题库 → Obsidian 语法笔记映射（2026-12）。

练习页的题目标注：category / tutorial_id / 题干 / 选项 / 解析 → 笔记文件名 + 精确小节标题。
只做确定性规则（不调用模型），每次出题/续学返回给前端。
"""
from __future__ import annotations

import re

from .grammar_notes import NOTE_FILES, heading_for_note

# 语法教程 1-28 → 对应笔记编号（教程标题与 20 篇语法笔记一一对应）
TUTORIAL_CODES = {
    1: ["08"], 2: ["06"], 3: ["02"], 4: ["04"], 5: ["05"], 6: ["03"],
    7: ["09", "18"], 8: ["10", "06"], 9: ["12"], 10: ["12"], 11: ["07"],
    12: ["19"], 13: ["11"], 14: ["16"], 15: ["15"], 16: ["17"], 17: ["14"],
    18: ["13"], 19: ["20"], 20: ["06"], 21: ["10"], 22: ["14", "17"],
    23: ["15", "12"], 24: ["06"], 25: ["05", "08"], 26: ["04"], 27: ["06"],
    28: ["06", "19"],
}

# 没有 tutorial_id 的题目按 category 先给主笔记（后续再按题干/解析细分）
CATEGORY_CODES = {
    "从句·名词性": ["15"], "从句·定语": ["16"], "从句·状语": ["17"],
    "动词·主谓一致": ["11"], "动词·情态": ["10"], "动词·情态动词": ["10"],
    "动词·时态": ["12"], "动词·语态": ["07"], "动词·非谓语": ["19"],
    "句式·倒装": ["13"], "句式·反意": ["06"], "句式·句型": ["06"],
    "句式·引语": ["15", "12"], "句式·强调": ["20"], "句式·条件": ["14", "17"],
    "句式·特殊": ["06", "19"], "句式·疑问": ["06"], "句式·虚拟": ["14"],
    "教程配套": ["08"], "浙江真题·词汇语法": [], "词汇·固定搭配": ["09"],
    "词汇·短语动词": ["10"], "词汇·词义辨析": [],
    "词法·介连": ["09"], "词法·代词": ["04"], "词法·冠数": ["03"],
    "词法·名词": ["02"], "词法·形副": ["05"], "词法·语序": ["05"],
    "词法·限定词": ["04"],
}

_TUT_HEADING_DEFAULT = {
    "01": "一、核心区别一句话", "02": "一、名词分类", "03": "一、冠词分类",
    "04": "一、代词分类", "05": "三、形容词用法", "06": "一、简单句是什么",
    "07": "一、主动变被动的三步", "08": "十一、六种成分速判与双宾 / 宾补",
    "09": "一、介词的核心功能", "10": "七、动词五大分类与系动词 / 助动词 / 使役 / 情态",
    "11": "一、总纲：就近 vs 就远", "12": "一、16 时态总表（先看骨架）",
    "13": "二、部分倒装（只提前 be / 助动词 / 情态动词）",
    "14": "一、三大时间框架（if条件句）", "15": "二、四类名词性从句一览",
    "16": "二、关系代词的选择", "17": "一、时间状语从句",
    "18": "一、并列连词", "19": "一、三种形式总览",
    "20": "一、It is / was + 被强调部分 + that / who + 其余",
}


def _text(q: dict, full: bool = False) -> str:
    opts = " ".join(str(v) for k, v in (q.get("options") or {}).items())
    parts = [q.get("question"), q.get("translation"), q.get("hint"), opts,
             q.get("answer"), q.get("category"), q.get("question_type")]
    s = " ".join(str(x) for x in parts if x)
    if full:
        s += " " + str(q.get("explanation") or "")
    return s


def _infer_tense(text: str) -> str:
    t = text or ""
    if re.search(r"had\s+been\s+\w+|had\s+\w+ed|had\s+done|过去完成", t, re.I):
        return "过去完成时"
    if re.search(r"has\s+been\s+\w+|have\s+been\s+\w+|have\s+\w+ed|has\s+\w+ed|since\s+|already|现在完成", t, re.I):
        return "现在完成时"
    if re.search(r"was\s+\w+ing|were\s+\w+ing|过去进行", t, re.I):
        return "过去进行时"
    if re.search(r"\bis\s+\w+ing\b|\bare\s+\w+ing\b|现在进行", t, re.I):
        return "现在进行时"
    if re.search(r"will\s+\w+|be\s+going\s+to|一般将来", t, re.I):
        return "一般将来时"
    if re.search(r"yesterday|ago|last\s+(?:week|year|night)|一般过去|\bwas\b|\bwere\b|\bdid\b", t, re.I):
        return "一般过去时"
    if re.search(r"every\s+day|usually|always|often|一般现在|\bis\b|\bare\b", t, re.I):
        return "一般现在时"
    return ""


def _heading(code: str, q: dict, root: str, full: str) -> str:
    synth = {"grammar": q.get("category", ""), "tense": _infer_tense(root + " " + full),
             "point": root + " " + full}
    h = heading_for_note(NOTE_FILES[code], synth)
    if not h or h == _TUT_HEADING_DEFAULT.get(code):
        # 解析文本常带有准确考点关键词；用它再判一次
        h2 = heading_for_note(NOTE_FILES[code], {"grammar": q.get("category", ""),
                                                "tense": synth["tense"],
                                                "point": full})
        if h2:
            h = h2
    return h or _TUT_HEADING_DEFAULT.get(code, "")


def _infer_codes(q: dict, root: str, full: str) -> list[str]:
    """无 tutorial_id 的题目：按题干/选项/解析规则归类。"""
    t = root + " " + full
    cat = q.get("category", "")
    opts = " ".join(str(v) for k, v in (q.get("options") or {}).items())
    low = t.lower()
    codes: list[str] = []

    def add(c):
        if c not in codes:
            codes.append(c)

    if cat in ("词汇·固定搭配", "词汇·短语动词", "词汇·词义辨析"):
        if cat == "词汇·固定搭配":
            return ["09"]
        if cat == "词汇·短语动词":
            return ["10"]
        # 词义辨析：按选项词性/解析线索
        if re.search(r"形容词|副词|-ing\b|-ed\b|\w+ly\b", opts + " " + full, re.I):
            return ["05"]
        if re.search(r"名词|复数|所有格", full):
            return ["02"]
        if re.search(r"介词|短语", full):
            return ["09"]
        if re.search(r"动词|短语", full):
            return ["10"]
        return ["05"]

    if re.search(r"not only|not until|hardly|scarcely|no sooner|seldom|never|"
                 r"only\s+(in|by|on|when|after|with)|\bso\s+can\b|\bneither\s+can\b",
                 root, re.I):
        add("13")
        if "not until" in low:
            add("20")
        return codes
    if re.search(r"虚拟|would have|had\s+(?:you|he|she|they|it|we)\s+\w+|"
                 r"if\s+.*\bhad\b|wish\s+|would rather|as if|as though|"
                 r"suggest(?:ed|s)?\s+that|insist(?:ed|s)?\s+that|demand(?:ed|s)?\s+that|"
                 r"require(?:d|s)?\s+that|order(?:ed|s)?\s+that", root, re.I):
        add("14")
        return codes
    if re.search(r"\b(to\s+\w+|doing|done|being|having|compared|facing|lying|taking|"
                 r"working|to\s+have|to\s+be)\b", opts, re.I) or \
            re.search(r"非谓语|have\s+sth\s+done|had\s+\w+\s+done", root, re.I):
        add("19")
        return codes
    if re.search(r"\b(which|whose|whom|who|where|when)\b", opts, re.I) and \
            not re.search(r"\bwhat\b", opts, re.I):
        add("16")
        return codes
    if re.search(r"\b(what|whatever|whether|whoever)\b", opts, re.I) or \
            re.search(r"宾语从句|主语从句|表语从句|同位语从句|名词性从句", root):
        add("15")
        return codes
    if re.search(r"unless|although|though|because|while|until|as\s+long\s+as|"
                 r"even\s+if|so\s+that|in\s+order\s+that|since\b",
                 opts + " " + root, re.I):
        add("17")
        return codes
    if re.search(r"主谓一致|neither\s+.*nor|either\s+.*or|one\s+of|many\s+a|"
                 r"the\s+number\s+of|a\s+number\s+of|there\s+be|"
                 r"\b(?:days|years|members?|students?)\s*_{2,}", root, re.I):
        add("11")
        return codes
    if re.search(r"被动|be\s*\+?\s*过去分词|is believed|was thought|were\s+\w+ed|"
                 r"is\s+\w+ed|are\s+\w+ed|been\s+\w+ed", root, re.I):
        add("07")
        if "过去" in root or re.search(r"was\s+\w+ed|were\s+\w+ed", root, re.I):
            add("01")
        return codes
    if re.search(r"\b(must|could|should|may|might|can't|cannot|needn't|had\s+better)\b",
                 opts + " " + root, re.I):
        add("10")
        return codes
    # 冠词题：选项里出现 a / an / the / 零冠词(/) 的组合（优先于 most + 名词误判比较级）
    if "/" in opts or re.search(r"(^|[;\s/])(a|an|the)\b", opts, re.I) and \
            len(re.findall(r"\b(a|an|the)\b", opts, re.I)) >= 2:
        add("03")
        return codes
    if re.search(r"than|as\s+.*\s+as|more\s+\w+|most\s+\w+|比较级|最高级", root, re.I):
        add("05")
        return codes
    if re.search(r"\b(one|ones|it|that|those|this|these|both|either|neither|"
                 r"all|none|another|other|its|their|his|her)\b", opts, re.I):
        add("04")
        return codes
    if re.search(r"\b(in|on|at|of|to|for|with|by|from|about|into|over|under|"
                 r"after|before|between|among|through|against|without)\b", opts, re.I):
        add("09")
        return codes
    if re.search(r"时态|一般现在|一般过去|一般将来|现在完成|过去完成|进行时|"
                 r"\b(had|has|have|will|would|did|does|do|was|were|is|are)\b",
                 opts + " " + root, re.I):
        add("12")
        return codes
    if re.search(r"\b(and|but|or|so|because|although|though|unless|while)\b",
                 opts, re.I):
        add("18")
        return codes
    # 词义/词性兜底：优先看解析里的词性词，其次看选项本身
    if re.search(r"形容词|副词|-ing\b|-ed\b|\w+ly\b", opts + " " + full, re.I):
        add("05")
    elif re.search(r"名词|复数|所有格", full):
        add("02")
    elif re.search(r"介词", full):
        add("09")
    elif re.search(r"连词", full):
        add("18")
    elif re.search(r"动词", full):
        add("10")
    else:
        add("10")
    return codes


def practice_note_targets(q: dict) -> list[dict]:
    """返回练习题目对应的 [{file, heading}]（精确到 Obsidian 小节）。"""
    root = _text(q, full=False)
    full = _text(q, full=True)
    tid = q.get("tutorial_id")
    codes: list[str] = []
    forced: str | None = None
    cat = q.get("category", "")
    opts_vals = [str(v).strip().lower() for v in (q.get("options") or {}).values()]
    ans_val = str((q.get("options") or {}).get(q.get("answer"), "")).strip().lower()
    if tid in TUTORIAL_CODES:
        codes = list(TUTORIAL_CODES[tid])
        # 同一教程横跨多篇时按题干过滤（如 介连、条件句、间接引语、特殊句式）
        if tid == 7:
            if ans_val in ("although", "though", "because", "but", "so", "or", "and", "if", "unless", "while"):
                codes = ["18"]
            elif ans_val in ("in", "on", "at", "by", "for", "since", "with", "of", "to", "from", "about", "into", "after", "before", "under", "over"):
                codes = ["09"]
            else:
                codes = ["09", "18"]
        elif tid == 8:
            codes = ["10", "06"]
        elif tid == 25:
            codes = ["05"]
        elif tid == 28:
            if re.search(r"what\s+(a|an)?\s*\w+|how\s+\w+|感叹", root, re.I):
                codes = ["06"]
            elif re.search(r"let's|let us|please|don't|祈使", root, re.I):
                codes = ["06"]
            elif re.search(r"have\s|had\s|make\s|使役", root, re.I):
                codes = ["19"]
            else:
                codes = ["06"]
        elif tid == 22:
            codes = ["14"] if re.search(r"虚拟|would\s+\w+|与.*相反|had\s+\w+", root, re.I) else ["17"]
        elif tid == 23:
            codes = ["15"] if re.search(r"\b(if|whether)\b", root, re.I) else ["12"]
    if not codes:
        codes = list(CATEGORY_CODES.get(cat, []))
        if cat == "句式·条件":
            codes = ["14"] if re.search(r"虚拟|would\s+\w+|与.*相反|had\s+\w+", root, re.I) else ["17"]
        elif cat == "句式·引语":
            codes = ["15"] if re.search(r"\b(if|whether)\b", root, re.I) else ["12"]
        elif cat == "句式·特殊":
            codes = ["19"] if re.search(r"have\s+sth\s+done|had\s+.*\s+done|make|let|使役", root, re.I) else ["06"]
    # 分类级精确覆盖（避免错挂到泛章节/错误笔记）
    if cat == "句式·反意":
        codes = ["06"]; forced = "反义疑问句"
    elif cat == "句式·疑问":
        codes = ["06"]; forced = "三、疑问句"
    elif cat == "句式·特殊":
        if re.search(r"what|how", root, re.I):
            codes = ["06"]; forced = "四、感叹句"
        elif re.search(r"let's|let\s+\w+|let us|please|don't|祈使", root, re.I):
            codes = ["06"]; forced = "五、祈使句"
    elif cat == "句式·句型":
        if re.search(r"\bthere\b", root, re.I):
            codes = ["06"]; forced = "五种基本句型"
        elif re.search(r"\bit(?:'s|\s+(?:is|was))\s+\w+.*?\b(for|of)\s+\w+", root, re.I) or re.search(r"\bit\s+(takes|took|will\s+take)\b", root, re.I):
            codes = ["04"]; forced = "4. 形式主语和形式宾语"
        elif re.search(r"\bso\b.*\bthat\b", root, re.I) or re.search(r"\bsuch\b.*\bthat\b", root, re.I):
            codes = ["17"]; forced = "六、结果状语从句"
        elif re.search(r"\btoo\b.*\bto\b", root, re.I):
            codes = ["19"]; forced = "六、作状语（最高频考点）"
        elif re.search(r"the\s+more|not\s+so\s+\w+\s+as", root, re.I):
            codes = ["05"]; forced = "四、形容词比较级"
    elif cat == "句式·引语":
        if re.search(r"\b(if|whether)\b", root, re.I):
            codes = ["15"]; forced = "四、宾语从句（5 小类）"
        elif re.search(r"\bwould\b", root, re.I):
            codes = ["12"]; forced = "五、过去将来时"
        else:
            codes = ["12"]; forced = "三、一般过去时"
    elif cat == "词法·冠数":
        codes = ["03"]
        if ";" in ans_val or ans_val in ("a", "an"):
            forced = "五、a / an：看音不看字母"
        elif ans_val == "/":
            forced = "四、零冠词"
        elif ans_val == "the":
            forced = "二、定冠词 (The)"
        else:
            forced = "一、冠词分类"
    elif cat == "词法·限定词":
        codes = ["04"]; forced = "七、不定代词"
    elif cat == "词法·语序":
        if re.search(r"what\s+a|how\s+\w+", root, re.I):
            codes = ["06"]; forced = "四、感叹句"
    elif cat == "词法·介连":
        if ans_val in ("although", "though", "because", "but", "so", "or", "and", "if", "unless", "while"):
            codes = ["18"]
        elif ans_val.startswith("because of"):
            codes = ["09"]; forced = "五、原因、目的、对象介词"
        elif ans_val in ("in", "on", "at", "by", "for", "since", "with", "of", "to", "from", "about", "into", "after", "before", "under", "over"):
            codes = ["09"]
    if not codes:
        codes = _infer_codes(q, root, full)
    if not codes:
        codes = ["10"]
    # 去重 + 最多 3 个
    uniq: list[str] = []
    for c in codes:
        if c in NOTE_FILES and c not in uniq:
            uniq.append(c)
    out = []
    for c in uniq[:3]:
        out.append({"file": NOTE_FILES[c], "heading": forced or _heading(c, q, root, full)})
    return out


def practice_meta(q: dict) -> dict:
    targets = practice_note_targets(q)
    return {"grammar": q.get("category", ""),
            "point": q.get("point", "") or q.get("category", ""),
            "notes": [t["file"] for t in targets],
            "note_targets": targets}
