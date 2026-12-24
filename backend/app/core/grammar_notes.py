# -*- coding: utf-8 -*-
"""句子翻译题 → Obsidian 语法笔记映射（2026-12）。

目标：每道翻译题都能看到它练的语法知识点，并对应到
`D:/学无止境/专升本英语/01..20` 的笔记文件名，点击可直接在 Obsidian 打开。

映射依据：句子自身的 grammar / tense / point（题库已人工标注的字段）。
只做确定性关键词匹配，不调用模型；新增题目只要字段规范即可自动得到笔记标注。
"""
from __future__ import annotations

import re

NOTE_FILES = {
    "01": "01-过去式和过去分词的区别",
    "02": "02-名词",
    "03": "03-冠词",
    "04": "04-代词",
    "05": "05-形容词",
    "06": "06-简单句构成",
    "07": "07-被动语态",
    "08": "08-句子成分",
    "09": "09-介词",
    "10": "10-动词",
    "11": "11-主谓一致",
    "12": "12-动词时态",
    "13": "13-倒装句",
    "14": "14-虚拟语气",
    "15": "15-名词性从句",
    "16": "16-定语从句",
    "17": "17-状语从句",
    "18": "18-连词",
    "19": "19-非谓语动词",
    "20": "20-强调句与省略",
}


def _note_codes(sentence: dict) -> list[str]:
    """返回该题对应的笔记编号列表（按相关度排序、去重）。"""
    grammar = str(sentence.get("grammar") or "").strip()
    tense = str(sentence.get("tense") or "").strip()
    point = str(sentence.get("point") or "").strip()
    out: list[str] = []

    def add(code: str) -> None:
        if code in NOTE_FILES and code not in out:
            out.append(code)

    # ① 句子语法类型（题库 grammar 字段）
    if "倒装强调句" in grammar:
        add("13")
        add("20")
    elif "非谓语" in grammar:
        add("19")
    elif "名词性从句" in grammar:
        add("15")
    elif "定语从句" in grammar:
        add("16")
    elif "状语从句" in grammar:
        add("17")
    elif "被动语态" in grammar:
        add("07")
    elif "比较结构" in grammar:
        add("05")
    elif "并列句" in grammar:
        add("18")
    # 简单句不默认挂 06：只有下面的具体考点命中（疑问句/祈使句/五种句型等）
    # 才挂对应小节；避免「简单句是什么」这种泛泛链接盖住真正的非谓语/时态考点。

    # ② 时态 / 语法标签（题库 tense 字段可能直接写了从句或被动）
    if "虚拟" in tense:
        add("14")
    if "被动" in tense:
        add("07")
        if "过去" in tense:
            add("01")
    if any(x in tense for x in ("一般现在时", "一般过去时", "一般将来时",
                                "现在进行时", "过去进行时", "现在完成时", "过去完成时")):
        add("12")
    if "情态动词" in tense:
        add("10")
    if "比较结构" in tense:
        add("05")
    if "定语从句" in tense:
        add("16")
    if "名词性从句" in tense:
        add("15")
    if "状语从句" in tense:
        add("17")
    if "倒装强调句" in tense:
        add("13")
        add("20")

    # ③ 题目具体考点（题库 point 字段）
    if re.search(r"形式主语|形式宾语|it\s*作形式|it\s*形式|It\s*形式", point, re.I):
        add("04")                        # 04-代词 §4 形式主语和形式宾语
        if re.search(r"to\s*do|不定式", point, re.I):
            add("19")
        if re.search(r"that", point, re.I):
            add("15")
    if re.search(r"非谓语|不定式|动名词|to\s*do|现在分词|过去分词作|with\s*复合结构|with复合结构|for\s*doing",
                 point, re.I):
        add("19")
    if re.search(r"过去分词|过去式|三态", point, re.I):
        add("01")
    if re.search(r"have\s*\+?\s*过去分词|has\s*\+?\s*过去分词|had\s*\+?\s*过去分词|完成时",
                 point, re.I):
        add("12")
        add("01")
    if re.search(r"被动|be\s*\+?\s*过去分词", point, re.I):
        add("07")
        if "过去分词" in point:
            add("01")
    if re.search(r"虚拟|suggest\s*后从句|insist\s*后从句|should\s*后从句", point, re.I):
        add("14")
    if re.search(r"情态|can\s*\+?do|can\s*后|can\s*do|must\s*\+?do|must\s*do|must\s*后|"
                 r"may\s*\+|could\s*not|had\s*to|should\s*\+?\s*动词原形", point, re.I):
        add("10")
    if re.search(r"及物动词|不及物动词|系动词|助动词|实义动词|短语动词", point):
        add("10")
    if re.search(r"主谓一致|one of", point, re.I):
        add("11")
    if re.search(r"定语从句|引导定语|关系代词|关系副词", point, re.I):
        add("16")
    if re.search(r"名词性从句|宾语从句|表语从句|主语从句|同位语从句", point, re.I):
        add("15")
    if re.search(r"状语从句|引导时间状语|引导原因状语|引导条件状语|引导让步状语|"
                 r"引导结果状语|引导目的状语|引导地点状语", point, re.I):
        add("17")
    if "倒装" in point:
        add("13")
    if re.search(r"强调|省略", point):
        add("20")
    if re.search(r"比较级|比较结构|than|as\s*\.\.\.\s*as", point, re.I):
        add("05")
    if re.search(r"并列|and\s*连接|but\s*连接|so\s*连接|or\s*连接|祈使句\s*\+\s*(and|or)",
                 point, re.I):
        add("18")
    if re.search(r"祈使句|祈使结构|祈使|there be", point, re.I):
        add("06")
    if re.search(r"主系表|主谓宾|主语\s*\+\s*实义动词|主语\s*\+\s*谓语|句子成分", point):
        add("08")
    if "冠词" in point:
        add("03")
    if re.search(r"名词所有格|复数|可数|不可数", point):
        add("02")
    if re.search(r"介词|of\s*短语|out of|instead of|by doing|for doing|in case of", point, re.I):
        add("09")
    if "代词" in point:
        add("04")
    if re.search(r"there be", point, re.I):
        add("06")

    if not out:
        add("06")
    return out


def notes_for_sentence(sentence: dict) -> list[str]:
    """返回该题对应的 Obsidian 笔记文件名列表。"""
    return [NOTE_FILES[c] for c in _note_codes(sentence)]


def heading_for_note(file: str, sentence: dict) -> str:
    """返回该笔记内最匹配的标题（Obsidian 原文标题，用于 file#Heading 跳转）。"""
    code = str(file or "")[:2]
    g = str(sentence.get("grammar") or "").strip()
    t = str(sentence.get("tense") or "").strip()
    pt = str(sentence.get("point") or "").strip()
    low = " ".join((g, t, pt)).lower()

    if code == "01":
        if any(k in low for k in ("have", "has", "had", "被动", "be+", "be +")):
            return "三、三种典型场景"
        if any(k in pt for k in ("拼写", "不规则", "三态", "过去式")):
            return "四、拼写上的陷阱"
        return "一、核心区别一句话"
    if code == "02":
        if "所有格" in pt:
            return "三、名词所有格"
        if "主谓一致" in pt:
            return "四、名词主谓一致"
        if any(k in pt for k in ("复数", "可数", "不可数", "单数")):
            return "二、名词单复数变化"
        return "一、名词分类"
    if code == "03":
        if "/" in pt and ";" in pt:
            return "一、冠词分类"
        if any(k in pt for k in ("不定冠词", "a/an", "a / an", "a和an")):
            return "三、不定冠词 (A/An)"
        if any(k in pt for k in ("定冠词", "the")):
            return "二、定冠词 (The)"
        if any(k in pt for k in ("零冠词", "不加冠词")):
            return "四、零冠词"
        if any(k in pt for k in ("固定搭配", "短语")):
            return "八、固定搭配清单（背）"
        return "一、冠词分类"
    if code == "04":
        if any(k in pt for k in ("形式主语", "形式宾语", "it 作形式", "it作形式")):
            return "4. 形式主语和形式宾语"
        if "反身代词" in pt:
            return "四、反身代词"
        if "物主代词" in pt:
            return "三、物主代词"
        if "指示代词" in pt:
            return "五、指示代词"
        if "疑问代词" in pt:
            return "六、疑问代词"
        if any(k in low for k in ("不定代词", "some", "any", "few", "little",
                                  "other", "another", "both", "either", "neither", "none",
                                  "each", "every")):
            return "七、不定代词"
        return "二、人称代词"
    if code == "05":
        if any(k in pt for k in ("比较", "than", "as...as", "as … as")):
            return "四、形容词比较级"
        if "顺序" in pt:
            return "二、形容词顺序"
        if "-ing" in pt or "-ed" in pt:
            return "1.4 -ing 和 -ed 形容词"
        return "三、形容词用法"
    if code == "06":
        if any(k in pt for k in ("反意疑问", "反义疑问")):
            return "反义疑问句"
        if any(k in pt for k in ("疑问句", "一般疑问", "特殊疑问", "选择疑问",
                                 "did 构成", "did构成", "do/does", "do 构成")):
            return "三、疑问句"
        if "感叹句" in pt:
            return "四、感叹句"
        if any(k in pt for k in ("祈使句", "let us", "动词原形")):
            return "五、祈使句"
        if any(k in pt for k in ("主系表", "主谓宾", "五种基本句型", "there be",
                                 "主语+实义", "主语 + 实义", "主谓结构")):
            return "五种基本句型"
        if any(k in pt for k in ("陈述句", "否定")):
            return "二、陈述句"
        return "一、简单句是什么"
    if code == "07":
        if any(k in pt for k in ("be+过去分词", "be + 过去分词", "be+ done", "be + done")):
            return "1. 结构信号：be + 过去分词"
        if any(k in t for k in ("一般现在", "一般过去", "一般将来", "现在进行",
                                "过去进行", "现在完成", "过去完成")):
            return "二、常用被动时态表（专升本必须掌握 9 种）"
        if any(k in pt for k in ("固定短语", "整体不动", "介词", "副词")):
            return "三、两个高频特殊考点"
        return "一、主动变被动的三步"
    if code == "08":
        if "形式主语" in pt:
            return "七、it 作形式主语"
        if "形式宾语" in pt:
            return "八、it 作形式宾语与四段式"
        if "it" in pt.lower() and "句型" in pt:
            return "九、it 引导的高频句型"
        return "十一、六种成分速判与双宾 / 宾补"
    if code == "09":
        if any(k in pt for k in ("时间", "when", "before", "after", "since", "until", "till")):
            return "二、时间介词（最常考）"
        if any(k in pt for k in ("地点", "方位")):
            return "三、地点/方位介词"
        if any(k in pt for k in ("方式", "手段", "工具", "by doing")):
            return "四、方式、手段、工具介词"
        if any(k in pt for k in ("原因", "目的", "对象")):
            return "五、原因、目的、对象介词"
        if any(k in pt for k in ("out of", "instead of", "of 短语", "of短语", "固定搭配", "短语")):
            return "六、高频介词固定搭配（背诵重点）"
        return "一、介词的核心功能"
    if code == "10":
        if any(k in pt for k in ("系动词", "及物", "不及物")):
            if "系动词" in pt:
                return "4. 系动词（判断划线动词是实义还是系动词）"
            return "2. 实义动词：及物 / 不及物"
        if any(k in pt for k in ("情态", "can", "must", "may", "could", "should", "had to")):
            return "8. 情态动词入门"
        if any(k in pt for k in ("过去式", "过去分词")):
            return "五、过去式和过去分词（Past Tense & Past Participle）"
        if any(k in pt for k in ("动名词", "现在分词")):
            return "四、动名词和现在分词（Gerund & Present Participle）"
        if any(k in pt for k in ("动词原形", "原形")):
            return "二、动词原形（Base Form）"
        if any(k in pt for k in ("第三人称单数", "三单")):
            return "三、第三人称单数（Third Person Singular）"
        return "七、动词五大分类与系动词 / 助动词 / 使役 / 情态"
    if code == "11":
        if "就近" in pt:
            return "二、就近原则"
        if "就远" in pt:
            return "三、就远原则"
        if any(k in pt for k in ("one of", "分数", "百分数", "every", "each", "there be", "集合")) \
                or re.search(r"\b(?:days|years|months|minutes|money|time|distance|news|maths|physics)\b", pt, re.I):
            return "四、其他必考情形"
        return "一、总纲：就近 vs 就远"
    if code == "12":
        if "现在完成进行" in pt or "现在完成进行" in t:
            return "七、完成时（最常考的一组）"
        if "现在完成" in pt or "现在完成" in t:
            return "1. 现在完成时（vs 一般过去时）"
        if "过去完成" in pt or "过去完成" in t:
            return '3. 过去完成时（"过去的过去"）'
        if "将来完成" in pt or "将来完成" in t:
            return "4. 将来完成时"
        if "完成时" in pt or "完成时" in t:
            return "七、完成时（最常考的一组）"
        if "一般现在" in t:
            return "二、一般现在时"
        if "一般过去" in t or "一般过去" in pt:
            return "三、一般过去时"
        if "一般将来" in t or "一般将来" in pt or "will" in pt:
            return "四、一般将来时"
        if "过去将来" in t:
            return "五、过去将来时"
        if any(k in t for k in ("现在进行", "过去进行", "将来进行")):
            return "六、进行时（现在 / 过去 / 将来）"
        return "一、16 时态总表（先看骨架）"
    if code == "13":
        if re.search(r"not only|not until|hardly|scarcely|seldom|never|no sooner|"
                     r"\bonly\b|\bso\b|\bsuch\b|neither|nor", pt, re.I):
            return "三、高频倒装句式"
        return "二、部分倒装（只提前 be / 助动词 / 情态动词）"
    if code == "14":
        if "wish" in pt or "if only" in pt:
            return "三、wish / if only 后的虚拟"
        if any(k in pt for k in ("would rather", "as if", "as though")):
            return "四、would rather / as if / as though"
        if any(k in pt for k in ("suggest", "insist", "命令", "要求", "建议", "should")):
            return "五、建议/命令/要求类动词 + (should) do（⭐必考）"
        if "it is (high) time" in low or "it is high time" in low:
            return "六、It is (high) time that…"
        if re.search(r"(^|\b)had\s+(?:you|he|she|they|we|it)\b|省略\s*if|if\s+省略", pt, re.I):
            return "二、省略if的倒装（高频考点⭐）"
        return "一、三大时间框架（if条件句）"
    if code == "15":
        if "主语从句" in pt:
            return "三、主语从句"
        if "宾语从句" in pt:
            return "四、宾语从句（5 小类）"
        if "表语从句" in pt:
            return "五、表语从句"
        if "同位语从句" in pt:
            return "六、同位语从句"
        return "二、四类名词性从句一览"
    if code == "16":
        if "不能用 which" in low or "不能用which" in low:
            return "三、不能用 which 的六种情况"
        if "不能用 that" in low or "不能用that" in low:
            return "四、不能用 that 的三种情况"
        if "as" in pt and "定语" in pt:
            return "五、as 引导限制性定语从句"
        if "介词 + 关系代词" in pt or "介词+关系代词" in pt:
            return "六、介词 + 关系代词"
        if "非限制" in pt:
            return "七、非限制性定语从句与 as / which"
        if any(k in pt for k in ("关系副词", "where", "when", "why")):
            return "九、关系副词的选择"
        return "二、关系代词的选择"
    if code == "17":
        if any(k in pt for k in ("时间", "when", "while", "before", "after", "since", "until", "till")):
            return "一、时间状语从句"
        if any(k in pt for k in ("条件", "if", "unless")):
            return "二、条件状语从句"
        if any(k in pt for k in ("原因", "because")):
            return "三、原因状语从句"
        if any(k in pt for k in ("让步", "although", "though", "whatever", "no matter")):
            return "四、让步状语从句"
        if any(k in pt for k in ("目的", "so that", "in order")):
            return "五、目的状语从句"
        if any(k in pt for k in ("结果", "so...that", "such...that")):
            return "六、结果状语从句"
        if "地点" in pt:
            return "七、地点状语从句"
        if "方式" in pt:
            return "八、方式状语从句"
        if "比较" in pt:
            return "九、比较状语从句"
        return "一、时间状语从句"
    if code == "18":
        if any(k in pt for k in ("not only", "both", "either", "neither", "关联")):
            return "二、关联连词"
        if any(k in pt for k in ("从属", "because", "although", "when", "if")):
            return "三、从属连词总表（按功能）"
        return "一、并列连词"
    if code == "19":
        if "作主语" in pt or "真正主语" in pt or "真主语" in pt:
            return "二、作主语"
        if ("作宾语" in pt or "真正宾语" in pt or "真宾语" in pt
                or any(k in pt for k in ("expect to do", "want to do", "hope to do",
                                          "agree to do", "ask sb to do",
                                          "promise to do", "decide to do"))):
            return "三、作宾语"
        if "作表语" in pt:
            return "四、作表语"
        if any(k in pt for k in ("作定语", "后置定语", "前置")):
            return "五、作定语（后置/前置）"
        if any(k in pt for k in ("作状语", "目的状语", "伴随状语", "方式状语")):
            return "六、作状语（最高频考点）"
        if re.search(r"be\s+\w+\s+to\s+do|形容词.*to\s*do|adj.*to\s*do", pt, re.I):
            return "六、作状语（最高频考点）"
        if any(k in pt for k in ("use sth to do", "used to do", "in order to")):
            return "六、作状语（最高频考点）"
        if any(k in pt for k in ("ask sb to do", "tell sb to do", "want sb to do",
                                 "help sb do", "let", "make")):
            return "七、作宾语补足语"
        if any(k in pt for k in ("宾语补足语", "宾补")):
            return "七、作宾语补足语"
        if any(k in pt for k in ("独立主格", "with 复合", "with复合")):
            return "八、独立主格"
        if "to do vs doing" in low:
            return "九、to do vs doing 意思不同（高频）"
        return "一、三种形式总览"
    if code == "20":
        if "省略" in pt:
            return "五、省略（可还原）"
        if "not until" in pt:
            return "3. not until 的三种表达"
        if any(k in pt for k in ("do / does / did", "do/does/did", "do 强调",
                                 "does 强调", "did 强调")):
            return "二、do / does / did 强调谓语"
        if "what" in pt:
            return "三、What 引导的强调（主语/宾语）"
        return "一、It is / was + 被强调部分 + that / who + 其余"
    return ""


def note_targets_for_sentence(sentence: dict) -> list[dict]:
    """返回 [{file, heading}]：可精确跳到 Obsidian 笔记内的对应知识点标题。"""
    out = []
    for code in _note_codes(sentence):
        f = NOTE_FILES[code]
        out.append({"file": f, "heading": heading_for_note(f, sentence)})
    return out
