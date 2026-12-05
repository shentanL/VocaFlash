# -*- coding: utf-8 -*-
"""词汇准入规则 —— 全系统唯一事实来源（2026-11 审计）。

为什么需要这个模块：
    词池统计、剩余新词、实际取词、轮次判断过去各自用一套条件（SQL 里的
    `_learn_cond`/`_blocked_cond` + Python 里的 `len>=3 and isalpha()`），
    导致「显示还有 2 个词却永远选不到」。现在统一走这里。

规则（严格但支持真实英语词形）：
    - NFC 规范化、去首尾空白；
    - 只允许「字母片段」，片段间只能有一个连字符 - 或撇号 ' / ’；
      首尾不能是分隔符，不允许连续分隔符；
    - 字母数 >= 4（按字母数量算，连字符/撇号不计）；
    - 全大写缩写（AIDS/DVD/TRUE）不进入学习池，但原因可查（不再静默丢词）；
    - 弯撇号 ’ 与直撇号 ' 视为等价（规范化时统一）。

对外只暴露两个函数：`classify(word)` 与 `normalize(word)`。
所有调用方（db.py / study.py / routers）必须用它们，不允许再写第二套规则。
"""
from __future__ import annotations

import re
import unicodedata

MIN_LETTERS = 3   # 绝对下限：少于 3 个字母一律不进池
SHORT_WORD_MIN_FREQ = 10
# 三字母词例外门槛（数据驱动，非直觉）：真题频率 ≥10 才放行。
# 依据生产库：专升本三字母词 230 个，129 个有频率；≥10 的 one(228)/get(151)/way(122)/
# new(117)/day(101)/use(87) 都是考试核心词；<10 的多为 car/job/ask 等考纲存疑边缘词。

# 字母片段 + 单分隔符连接；不允许首尾或连续分隔符
_ALLOWED_RE = re.compile(r"^[A-Za-z]+(?:[-'’][A-Za-z]+)*$")

# 规范化后用于去重/比较的分隔符统一形式
_QUOTE_MAP = {"\u2019": "'", "\u2018": "'", "\u02bc": "'"}


def normalize(word: str) -> str:
    """去重/比较用的规范形式：NFC + strip + 弯撇号统一 + casefold。

    注意：这只用于「判断是不是同一个词」，展示始终用原始词形。
    """
    s = unicodedata.normalize("NFC", str(word or "")).strip()
    for k, v in _QUOTE_MAP.items():
        s = s.replace(k, v)
    return s.casefold()


def letter_count(word: str) -> int:
    """字母数量（连字符、撇号、数字都不计）。用于长度门槛与排序。"""
    return sum(1 for ch in str(word or "") if ch.isalpha())


def classify(word: str, exam_freq: int | None = None) -> tuple[bool, str]:
    """判断一个词能否进入学习池。

    Args:
        word: 词形
        exam_freq: 该词的真题频率（数据驱动三字母词准入；None 视为未知 → 不放行）

    Returns:
        (eligible, reason) —— reason 为空表示通过；否则是排除原因代码：
        empty / too_short / invalid_format / all_caps_acronym / short_low_freq
    """
    raw = unicodedata.normalize("NFC", str(word or "")).strip()
    if not raw:
        return False, "empty"
    if not _ALLOWED_RE.match(raw):
        return False, "invalid_format"
    n = letter_count(raw)
    if n < MIN_LETTERS:
        return False, "too_short"
    # 三字母词：只有真题频率 ≥ 门槛才放行（V2.1，2026-12-05）
    if n < 4 and int(exam_freq or 0) < SHORT_WORD_MIN_FREQ:
        return False, "short_low_freq"
    # 全大写缩写：保留在词库里可查，但不进背单词池（无拼写训练价值）
    if raw.isupper():
        return False, "all_caps_acronym"
    return True, ""


def admission(word: str, exam_freq: int | None = None,
              already_learned: bool = False, deck_ok: bool = True) -> str:
    """准入分类（V2.1 可观测性）：ELIGIBLE / LOW_PRIORITY / EXCLUDED_*。

    - LOW_PRIORITY：三字母但频率过门槛（可学，但排在四字母词后）
    - EXCLUDED_ALREADY_LEARNED：已有复习记录（不是新词候选）
    - EXCLUDED_DECK_RULE：分库规则不允许（如专升本只背 core 层）
    """
    ok, reason = classify(word, exam_freq)
    if not ok:
        return "EXCLUDED_INVALID" if reason in ("invalid_format", "empty") else                ("EXCLUDED_TOO_SHORT" if reason in ("too_short", "short_low_freq") else
                "EXCLUDED_ACRONYM")
    if already_learned:
        return "EXCLUDED_ALREADY_LEARNED"
    if not deck_ok:
        return "EXCLUDED_DECK_RULE"
    if letter_count(word) < 4:
        return "LOW_PRIORITY"
    return "ELIGIBLE"


def is_eligible(word: str, exam_freq: int | None = None) -> bool:
    return classify(word, exam_freq)[0]


def filter_eligible(rows, key: str = "word"):
    """按准入规则过滤一批词条（rows 为 dict 列表，保持原顺序）。"""
    out = []
    for r in rows:
        if is_eligible(r.get(key, "") if isinstance(r, dict) else r):
            out.append(r)
    return out


def reason_label(reason: str) -> str:
    """给报告/调试用的中文说明。"""
    return {
        "": "通过",
        "empty": "空词",
        "too_short": "字母数不足 3",
        "short_low_freq": "三字母词且真题频率 <10",
        "invalid_format": "含非法字符（数字/空格/首尾或连续分隔符）",
        "all_caps_acronym": "全大写缩写",
    }.get(reason, reason or "通过")
