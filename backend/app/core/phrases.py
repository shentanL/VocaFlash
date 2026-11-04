# -*- coding: utf-8 -*-
"""固定搭配学习服务: 今日计划 + FSRS 间隔重复(简化 SM-2)。

规则(用户拍板 2026-09):
- 每天组数: 第1周 5 组, 每周 +1, 第4周起 8 组封顶(per_day = min(5 + done_days//7, 8))
- 排序优先级: 今日复习词(0) > 今日新词(1) > 其他核心(2); 组内由简单到困难(语法难度综合排序)
- 语法难度综合: 结构复杂度(sb/sth/to do/doing 占位符) + 句式类 + 短语长度 + 分类加成
- 数据: 中考 + 专升本混合(当前 phrase_detail 为专升本核心 500, 中考短语后续并入)
- 学习形式: 像单词卡, 背面讲透(释义/双语例句/英文例句/同义词/用法/辨析)
"""
import json
import re
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"

_DETAIL = None
_ORDER = None


def load_detail() -> dict:
    global _DETAIL
    if _DETAIL is None:
        _DETAIL = json.loads((_DATA / "phrase_detail.json").read_text(encoding="utf-8"))
    return _DETAIL


def core_order() -> dict:
    """phrase -> 序号(真题频次降序, 序号小=核心)"""
    global _ORDER
    if _ORDER is None:
        core = json.loads((_DATA / "phrase_core500.json").read_text(encoding="utf-8"))
        _ORDER = {it["phrase"]: i for i, it in enumerate(core)}
    return _ORDER


def per_day(done_days: int) -> int:
    return min(5 + done_days // 7, 8)


def _today_words(db, today: str):
    """今日复习词 / 今日新学词 两个集合(≥4 字母, 过滤虚词误匹配)。"""
    review, new = set(), set()
    for w in db.today_words(today):
        word = (w.get("word") or "").lower()
        if len(word) < 4:
            continue
        (new if w.get("is_new") else review).add(word)
    return review, new


def _difficulty(phrase: str, cat: str = "") -> int:
    """语法难度综合评分(0-12, 越大越难): 结构复杂度 + 非谓语 + 句式 + 长度 + 分类。"""
    score = 0
    low = phrase.lower()
    # 含 sb/sth/one's 等补语占位符(需掌握接什么成分)
    if re.search(r"\b(sb|sth|somebody|something|sb's|one's|ones|someone)\b", low):
        score += 3
    # 非谓语结构
    if re.search(r"\bto do\b", low):
        score += 2
    if re.search(r"\bdoing\b", low):
        score += 1
    # 句式类
    if re.match(r"^(it|there|find it|make it|had better|would rather)\b", low):
        score += 2
    # 长度
    wc = len(low.split())
    if wc >= 6:
        score += 2
    elif wc >= 4:
        score += 1
    # 分类加成
    if cat == "固定句式":
        score += 2
    elif cat in ("动词+sb+to do", "to doing 易混", "只接 to do", "只接 doing"):
        score += 1
    return score


def card_for(db, phrase: str) -> dict:
    detail = load_detail().get(phrase, {})
    st = db.phrase_get(phrase) or {}
    return {
        "phrase": phrase,
        "meaning": detail.get("meaning", ""),
        "cat": detail.get("cat", ""),
        "examples": detail.get("examples", []),
        "en_examples": detail.get("en_examples", []),
        "synonyms": detail.get("synonyms", []),
        "usage": detail.get("usage", ""),
        "diff": detail.get("diff", ""),
        "reps": st.get("reps", 0),
    }


def today_plan(db, today: str) -> dict:
    """今日固定搭配计划: 无复习机制, 每天学 per_day 组新的(学过的不再出现)。"""
    detail = load_detail()
    order = core_order()
    states = db.phrase_all_states()
    n = per_day(db.phrase_done_count())

    # 未学过的短语(无复习机制, 学过的不再出现)
    learned = set(states.keys())
    new = [ph for ph in detail if ph not in learned]

    # 排序优先级: 今日复习词(0) > 今日新词(1) > 其他核心(2); 组内由简单到困难(语法难度综合)
    review_words, new_words = _today_words(db, today)

    def hit_rank(ph):
        low = ph.lower()
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in review_words):
            return 0
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in new_words):
            return 1
        return 2

    new.sort(key=lambda ph: (hit_rank(ph), _difficulty(ph, detail[ph].get("cat", "")), order.get(ph, 9999)))

    plan = new[:n]

    return {
        "per_day": n,
        "done_days": db.phrase_done_count(),
        "done_today": db.phrase_done_today(today),
        "new_remaining": len(new) - len(plan),
        "cards": [card_for(db, ph) for ph in plan],
    }


def review(db, phrase: str, correct: bool, today: str) -> dict:
    """标记该搭配已学过(固定搭配无复习机制)。返回更新后的卡片状态。"""
    st = db.phrase_get(phrase) or {}
    correct_n = (st.get("correct") or 0) + (1 if correct else 0)
    wrong_n = (st.get("wrong") or 0) + (0 if correct else 1)
    reps = (st.get("reps") or 0) + 1
    # 只标记学过(写一条记录, due_date=今天), 不做 FSRS 间隔; today_plan 据此排除已学
    db.phrase_set(phrase, today, 0, reps, today, correct_n, wrong_n)
    return {"phrase": phrase, "reps": reps, "correct": correct_n, "wrong": wrong_n}
