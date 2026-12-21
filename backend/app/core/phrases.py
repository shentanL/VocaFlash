# -*- coding: utf-8 -*-
"""固定搭配学习服务：独立 FSRS 间隔重复 + 到期复习 + 错题闭环。

规则（2026-11 改造，依据 VOCAFLASH_PHRASE_AGENT_MASTER_PROMPT）：
- 每日配额: per_day(done_days) = min(5 + done_days // 7, 8)，done_days 取 phrase_done 天数
- 取词顺序: 先到期/逾期复习（最逾期优先 → stability 低优先），不足配额再用新短语补足
- 新短语排序: 今日复习词命中(0) > 今日新学词命中(1) > 其他(2)，再按语法难度、core 排名
- 评分: 四档 again/hard/good/easy → FSRS Rating 1/2/3/4（旧 correct 布尔映射 Good/Again）
- 状态: 未学习 / 复习中 / 长期保持（fsrs_state=Review 且 interval_days >= LONG_TERM_DAYS）
- 正式复习: 首次学习或 due_date <= today，更新短语 FSRS；额外练习只记事件不改排程
- 与单词模块完全隔离：不写 review_state / session_answers
"""
import datetime
import json
import math
import os
import re
from pathlib import Path

from fsrs import Card, Rating

from .srs import _scheduler, _to_dt
from . import flags

_DATA = Path(__file__).resolve().parent.parent / "data"

_DETAIL = None
_ORDER = None

LONG_TERM_DAYS = 30          # 长期保持阈值（单一常量，不得另设）
DEFAULT_EXAM_DATE = "2027-04-01"   # 浙江省统招专升本文化课考试（可用 VOCAFLASH_PHRASE_EXAM_DATE 覆盖）
TARGET_BUFFER_DAYS = 21            # 新学/积压至少考前 3 周完成，留复习冲刺
MIN_NEW_PER_DAY = 10
MAX_NEW_PER_DAY = 20
MIN_REVIEW_PER_DAY = 10
MAX_REVIEW_PER_DAY = 20
RATING_MAP = {"again": 1, "hard": 2, "good": 3, "easy": 4}
RATING_NAMES = {1: "again", 2: "hard", 3: "good", 4: "easy"}


def load_detail() -> dict:
    global _DETAIL
    if _DETAIL is None:
        _DETAIL = json.loads((_DATA / "phrase_detail.json").read_text(encoding="utf-8"))
    return _DETAIL


def core_order() -> dict:
    """phrase -> 序号（真题频次降序，序号小=核心）。重复项保留首次出现的排名。"""
    global _ORDER
    if _ORDER is None:
        core = json.loads((_DATA / "phrase_core500.json").read_text(encoding="utf-8"))
        order = {}
        for i, it in enumerate(core):
            ph = it["phrase"] if isinstance(it, dict) else it
            if ph not in order:          # 去重：保留最靠前的排名
                order[ph] = i
        _ORDER = order
    return _ORDER


def per_day(done_days: int) -> int:
    return min(5 + done_days // 7, 8)


def quota_for(done_days: int, due_count: int = 0) -> int:
    """WP6 A：基础配额 + 逾期 backlog 加成，封顶 10；开关可回滚。"""
    base = per_day(done_days)
    if not flags.enabled("phrase_backlog_quota", True):
        return base
    extra = 0
    if due_count > base * 2:
        extra = 1
    if due_count > base * 4:
        extra = 2
    return min(10, base + extra)


def _today_words(db, today: str):
    """今日复习词 / 今日新学词两个集合（≥4 字母，过滤虚词误匹配）。"""
    review, new = set(), set()
    for w in db.today_words(today):
        word = (w.get("word") or "").lower()
        if len(word) < 4:
            continue
        (new if w.get("is_new") else review).add(word)
    return review, new


def _difficulty(phrase: str, cat: str = "") -> int:
    """语法难度综合评分（0-12，越大越难）：结构复杂度 + 非谓语 + 句式 + 长度 + 分类。"""
    score = 0
    low = phrase.lower()
    if re.search(r"\b(sb|sth|somebody|something|sb's|one's|ones|someone)\b", low):
        score += 3
    if re.search(r"\bto do\b", low):
        score += 2
    if re.search(r"\bdoing\b", low):
        score += 1
    if re.match(r"^(it|there|find it|make it|had better|would rather)\b", low):
        score += 2
    wc = len(low.split())
    if wc >= 6:
        score += 2
    elif wc >= 4:
        score += 1
    if cat == "固定句式":
        score += 2
    elif cat == "动词短语":
        score += 1
    return score


def state_label(st) -> str:
    """unlearned / learning / long_term（长期保持仍需按期复习）。"""
    if not st:
        return "unlearned"
    if int(st.get("fsrs_state") or 1) == 2 and int(st.get("interval_days") or 0) >= LONG_TERM_DAYS:
        return "long_term"
    return "learning"


def card_for(db, phrase: str, st=None) -> dict:
    detail = load_detail().get(phrase, {})
    if st is None:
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
        "reps": (st or {}).get("reps", 0),
        "due_date": (st or {}).get("due_date"),
        "interval_days": (st or {}).get("interval_days", 0),
        "state": state_label(st),
    }


def _fsrs_review(st, rating: int, today: datetime.date) -> dict:
    """用项目同一个 FSRS Scheduler 推进短语状态（独立于单词 review_state）。"""
    now = datetime.datetime(today.year, today.month, today.day, tzinfo=datetime.timezone.utc)
    prev_state = int((st or {}).get("fsrs_state") or 1)
    prev_reps = int((st or {}).get("reps") or 0)
    prev_lapses = int((st or {}).get("lapses") or 0)
    if st and st.get("stability") is not None:
        card = Card.from_dict({
            "card_id": 0,
            "state": prev_state,
            "step": int(st.get("fsrs_step") or 0),
            "stability": float(st["stability"]),
            "difficulty": float(st.get("difficulty") or 0),
            "due": _to_dt(st.get("due_date"), today).isoformat(),
            "last_review": _to_dt(st.get("last_review"), today).isoformat(),
        })
    else:
        card = Card(card_id=0)
    new_card, _log = _scheduler.review_card(card, Rating(int(rating)), now)
    return {
        "due_date": new_card.due.date().isoformat(),
        "interval_days": max(0, (new_card.due.date() - today).days),
        "stability": round(float(new_card.stability or 0), 4),
        "difficulty": round(float(new_card.difficulty or 0), 4),
        "fsrs_state": int(new_card.state),
        "fsrs_step": int(getattr(new_card, "step", 0) or 0),
        "reps": prev_reps + 1,
        "lapses": prev_lapses + (1 if int(rating) == 1 and prev_state == 2 else 0),
        "last_review": today.isoformat(),
    }


def exam_schedule(today: str) -> dict:
    """考试日期 / 目标完成日 / 剩余天数（默认 2027-04-01，考前 21 天完成新学）。"""
    exam_s = os.environ.get("VOCAFLASH_PHRASE_EXAM_DATE", DEFAULT_EXAM_DATE)
    try:
        exam_d = datetime.date.fromisoformat(exam_s)
    except ValueError:
        exam_d = datetime.date.fromisoformat(DEFAULT_EXAM_DATE)
    today_d = datetime.date.fromisoformat(today)
    target_d = exam_d - datetime.timedelta(days=TARGET_BUFFER_DAYS)
    return {
        "exam_date": exam_d.isoformat(),
        "target_date": target_d.isoformat(),
        "days_to_exam": max(0, (exam_d - today_d).days),
        "days_to_target": max(1, (target_d - today_d).days),
    }


def _daily_quota(remaining: int, days_to_target: int, lo: int, hi: int) -> int:
    """按剩余量/剩余天数动态计算每日量，至少 lo、封顶 hi；已清空返回 0。"""
    if remaining <= 0:
        return 0
    need = math.ceil(remaining / max(1, days_to_target))
    return max(lo, min(hi, need))


def today_plan(db, today: str) -> dict:
    """今日计划：复习与新学分开配额；到期优先、新学补足；按考试日动态加速。"""
    detail = load_detail()
    order = core_order()
    states = db.phrase_all_states()
    done_days = db.phrase_done_count()
    answered = db.phrase_formal_today(today)
    due_rows = [r for r in db.phrase_due_rows(today) if r["phrase"] not in answered]
    sched = exam_schedule(today)
    days_to_target = sched["days_to_target"]

    review_words, new_words = _today_words(db, today)

    def hit_rank(ph):
        low = ph.lower()
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in review_words):
            return 0
        if any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in new_words):
            return 1
        return 2

    new_cand = [ph for ph in detail if ph not in states]
    if flags.enabled("phrase_frequency_first", True):
        # WP6 B：同命中优先级下先按真题频率（core 排名）取 Top-N
        new_cand.sort(key=lambda ph: (hit_rank(ph), order.get(ph, 9999),
                                      _difficulty(ph, detail[ph].get("cat", ""))))
    else:
        new_cand.sort(key=lambda ph: (hit_rank(ph), _difficulty(ph, detail[ph].get("cat", "")),
                                      order.get(ph, 9999)))
    # 按现状动态配额：剩余未学 / 到期积压 / 距目标日天数
    new_quota = _daily_quota(len(new_cand), days_to_target, MIN_NEW_PER_DAY, MAX_NEW_PER_DAY)
    review_quota = _daily_quota(len(due_rows), days_to_target, MIN_REVIEW_PER_DAY, MAX_REVIEW_PER_DAY)
    due_plan = due_rows[:review_quota]
    remaining_due = max(0, len(due_rows) - len(due_plan))
    new_plan = new_cand[:new_quota]

    cards = []
    for r in due_plan:
        c = card_for(db, r["phrase"], states.get(r["phrase"]))
        c.update({"is_formal": True, "event_type": "review"})
        cards.append(c)
    for ph in new_plan:
        c = card_for(db, ph, None)
        c.update({"is_formal": True, "event_type": "first_learn"})
        cards.append(c)

    total = len(detail)
    learned_n = len(states)
    return {
        "per_day": review_quota + new_quota,
        "review_quota": review_quota,
        "new_quota": new_quota,
        "done_days": done_days,
        "done_today": db.phrase_done_today(today),
        "due_count": len(due_rows),
        "due_in_plan": len(due_plan),
        "new_in_plan": len(new_plan),
        "remaining_due": remaining_due,
        "new_remaining": max(0, len(new_cand) - len(new_plan)),
        "in_plan": len(cards),
        "total_phrases": total,
        "learned": learned_n,
        "unlearned": max(0, total - learned_n),
        "progress_pct": round(learned_n / total * 100) if total else 0,
        "exam_date": sched["exam_date"],
        "target_date": sched["target_date"],
        "days_to_exam": sched["days_to_exam"],
        "days_to_target": days_to_target,
        "cards": cards,
    }


def review(db, phrase: str, rating: int, today: str, request_id: str = "",
           formal: bool = None) -> dict:
    """提交一次短语评分（1/2/3/4）。

    正式复习（首次学习或已到期）更新短语 FSRS；额外练习只记事件。
    幂等：同一 request_id 或同一短语同日已有正式评分 → 不重复推进。
    """
    if phrase not in load_detail():
        return {"error": "短语不存在"}
    rating = int(rating)
    if rating not in (1, 2, 3, 4):
        return {"error": "评分必须是 1/2/3/4"}
    st = db.phrase_get(phrase)
    st_dict = dict(st) if st else {}
    today_d = datetime.date.fromisoformat(today)

    # 首学 / 旧数据无 FSRS 状态 / 已到期 → 正式复习；否则额外练习
    is_formal = (st is None) or (st_dict.get("stability") is None) \
        or (str(st_dict.get("due_date") or "") <= today)
    if formal is False:
        is_formal = False

    if request_id:
        hit = db.phrase_event_by_request(request_id)
        if hit:
            return {"phrase": phrase, "cached": True, "rating": hit["rating"],
                    "due_date": hit["due_after"], "interval_days": hit["interval_days"],
                    "state": state_label(st_dict)}

    sched = _fsrs_review(st_dict if st else None, rating, today_d) if is_formal else None
    correct_n = int(st_dict.get("correct") or 0) + (1 if rating >= 3 else 0)
    wrong_n = int(st_dict.get("wrong") or 0) + (0 if rating >= 3 else 1)
    ts = datetime.datetime.now().isoformat(timespec="seconds")

    first = db.phrase_review_atomic(phrase, rating, is_formal, today, ts, request_id,
                                    sched, correct_n, wrong_n)
    if not first:
        cur = db.phrase_get(phrase) or {}
        return {"phrase": phrase, "duplicate": True, "rating": rating,
                "due_date": cur.get("due_date"), "interval_days": cur.get("interval_days"),
                "state": state_label(dict(cur) if cur else None)}

    new_st = db.phrase_get(phrase) or {}
    return {"phrase": phrase, "rating": rating, "rating_name": RATING_NAMES.get(rating),
            "is_formal": is_formal, "event_type": "formal_review" if is_formal else "extra_practice",
            "due_date": new_st.get("due_date"), "interval_days": new_st.get("interval_days"),
            "state": state_label(dict(new_st) if new_st else None),
            "reps": new_st.get("reps", 0), "correct": correct_n, "wrong": wrong_n}


def mistakes(db) -> dict:
    """错题本：最近一次 Again（真错题）与 Hard（提示性）分开返回。"""
    detail = load_detail()

    def enrich(rows, kind):
        out = []
        for r in rows:
            d = detail.get(r["phrase"], {})
            out.append({
                "phrase": r["phrase"], "meaning": d.get("meaning", ""), "cat": d.get("cat", ""),
                "due_date": r["due_date"], "interval_days": r["interval_days"],
                "reps": r["reps"], "state": state_label(r),
                "last_ts": r["last_ts"], "kind": kind,
            })
        return out

    again = enrich(db.phrase_mistake_rows(1), "again")
    hard = enrich(db.phrase_mistake_rows(2), "hard")
    return {"again": again, "hard": hard, "count": len(again), "hard_count": len(hard)}


def stats(db) -> dict:
    """短语统计：去重短语数口径，未学/复习中/长期保持/到期/Again。"""
    detail = load_detail()
    total = len(detail)
    rows = db.phrase_stats_rows()
    learned = rows["learned"]
    long_term = rows["long_term"]
    today = datetime.date.today().isoformat()
    sched = exam_schedule(today)
    review_quota = _daily_quota(rows["due"], sched["days_to_target"],
                               MIN_REVIEW_PER_DAY, MAX_REVIEW_PER_DAY)
    new_quota = _daily_quota(max(0, total - learned), sched["days_to_target"],
                             MIN_NEW_PER_DAY, MAX_NEW_PER_DAY)
    return {
        "total_phrases": total,
        "learned": learned,
        "unlearned": max(0, total - learned),
        "progress_pct": round(learned / total * 100) if total else 0,
        "learning": max(0, learned - long_term),
        "long_term": long_term,
        "due": rows["due"],
        "again_count": rows["again"],
        "done_days": db.phrase_done_count(),
        "review_quota": review_quota,
        "new_quota": new_quota,
        "per_day": review_quota + new_quota,
        "done_today": db.phrase_done_today(today),
        "exam_date": sched["exam_date"],
        "days_to_exam": sched["days_to_exam"],
        "long_term_threshold_days": LONG_TERM_DAYS,
    }


def all_cards(db, cat: str = "", limit: int = 0) -> dict:
    """全部短语回顾（额外练习）：不修改任何未到期 FSRS 状态。"""
    detail = load_detail()
    states = db.phrase_all_states()
    items = []
    for ph, d in detail.items():
        if cat and d.get("cat") != cat:
            continue
        c = card_for(db, ph, states.get(ph))
        c["is_formal"] = False
        c["event_type"] = "extra_practice"
        items.append(c)
    items.sort(key=lambda c: (c["state"] != "learning", c["cat"], c["phrase"]))
    if limit and limit > 0:
        items = items[:limit]
    return {"cards": items, "count": len(items), "mode": "extra_practice"}


def categories() -> list:
    from .phrase_taxonomy import category_order
    cats = {}
    for d in load_detail().values():
        c = d.get("cat") or "未分类"
        cats[c] = cats.get(c, 0) + 1
    return [{"cat": k, "count": v}
            for k, v in sorted(cats.items(), key=lambda x: (category_order(x[0]), -x[1]))]
