# -*- coding: utf-8 -*-
"""「从46到146」智能学习路径 API：阶段配置 + 起点诊断。

诊断 = 10 题（词汇3 + 语法4 + 阅读/综合3），按正确数定位起始阶段。
阶段 = 8 级，每级映射到具体功能与预计提分区间（浙江专升本 150 分卷）。
"""
import json
import logging
import random
from pathlib import Path

logger = logging.getLogger(__name__)

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/path", tags=["path"])

_DATA = Path(__file__).resolve().parent.parent / "data"

STAGES = [
    {"id": 1, "title": "音标地基", "score_from": 46, "score_to": 60,
     "why": "连单词都读不对，背了也白背。先认识 48 个音标，单词才能「背得下、记得住」。",
     "quest": "今天：跟读 10 个单词（发音挑战），认 5 个音标。",
     "href": "/pronounce", "deep_link": "/pronounce", "icon": "mic", "tone": "tone-red"},
    {"id": 2, "title": "核心词弹", "score_from": 60, "score_to": 75,
     "why": "阅读占 60 分，全靠词汇撑。先把专升本核心词（分层里的「核心」）过一遍。",
     "quest": "今天：背 20 个核心词（标准学习一轮，约 5 分钟）。",
     "href": "/study?deck=zhuanshengben", "deep_link": "/study?deck=zhuanshengben&mode=normal&auto=1", "icon": "layers", "tone": "tone-blue"},
    {"id": 3, "title": "语法骨架", "score_from": 75, "score_to": 90,
     "why": "时态、从句、虚拟语气是完形和翻译的命根子。先看教程口诀，再练题。",
     "quest": "今天：读 1 篇语法教程（约 5 分钟），做 1 组语法练习（10 题）。",
     "href": "/tutorials", "deep_link": "/tutorials?open=12", "icon": "book", "tone": "tone-green"},
    {"id": 4, "title": "词组弹药", "score_from": 90, "score_to": 100,
     "why": "考纲最爱考固定搭配和熟词僻义。词组背熟，完形/翻译白送分。",
     "quest": "今天：翻 10 个高频词组 + 5 个熟词僻义（词库标签页）。",
     "href": "/vocab", "deep_link": "/vocab?tab=phrases", "icon": "link", "tone": "tone-gold"},
    {"id": 5, "title": "阅读破题", "score_from": 100, "score_to": 115,
     "why": "阅读 60 分是最大头，提分最快。练真题阅读，学会「先题干后文章」。",
     "quest": "今天：做 1 篇真题阅读（约 10 分钟，做完对答案看解析）。",
     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=0", "icon": "grad", "tone": "tone-blue"},
    {"id": 6, "title": "完形通关", "score_from": 115, "score_to": 125,
     "why": "完形 20 分考基础，靠词组和语法积累。真题完形连做 3 篇找感觉。",
     "quest": "今天：做 1 篇真题完形（约 8 分钟）。",
     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=6", "icon": "grid", "tone": "tone-green"},
    {"id": 7, "title": "翻译+写作", "score_from": 125, "score_to": 135,
     "why": "翻译 30 分 + 写作 30 分是送分区。翻译有模板句型，写作背 3 篇范文。",
     "quest": "今天：做 1 套真题翻译（10 题自评），背 1 篇范文开头。",
     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam&source=2025_浙江_官方完整卷&section=8", "icon": "pencil", "tone": "tone-gold"},
    {"id": 8, "title": "真题冲刺", "score_from": 135, "score_to": 146,
     "why": "真题刷 3 遍：第 1 遍掐时间，第 2 遍逐题精读，第 3 遍只刷错题。",
     "quest": "今天：限时做 1 套真题的一个板块，错题进错题本并清掉。",
     "href": "/practice?tab=exam", "deep_link": "/practice?tab=exam", "icon": "trophy", "tone": "tone-red"},
]

# 每关真实达标条件（量化通关：数据驱动，不再"点一下就过"）
GOALS = {
 1: {"metric": "speak",  "need": 5,  "unit": "次发音跟读"},
 2: {"metric": "words",  "need": 20, "unit": "个核心词已掌握"},
 3: {"metric": "grammar","need": 15, "unit": "道语法答对"},
 4: {"metric": "wrong",  "need": 3,  "unit": "道错题已掌握"},
 5: {"metric": "read",   "need": 15, "unit": "道真题阅读答对"},
 6: {"metric": "cloze",  "need": 15, "unit": "道真题完形/选词/七选五答对"},
 7: {"metric": "self",   "need": 5,  "unit": "次翻译/写作自评"},
 8: {"metric": "total",  "need": 50, "unit": "道真题累计作答"},
}

def _stage_goal(stage_id: int) -> dict:
    return GOALS.get(stage_id, {"metric": "total", "need": 1, "unit": "次"})


@router.get("/status")
def path_status(request: Request):
    """实时聚合每关真实达标数据（量化通关：达标才可打卡推进）。"""
    db = request.app.state.db
    stats = {
        "speak": 0, "words": 0, "grammar": 0, "wrong": 0,
        "read": 0, "cloze": 0, "self": 0, "total": 0,
    }
    def _safe(key, fn):
        """单指标聚合失败降级为 0 并留痕(历史: 统计静默 0 导致关卡全卡死)。"""
        try:
            stats[key] = fn()
        except Exception:
            logger.debug("path 指标 %s 聚合失败", key, exc_info=True)
    _safe("speak", lambda: db.speak_attempts_total())
    _safe("words", lambda: db._query(
        "SELECT COUNT(*) FROM review_state rs JOIN words w ON w.id=rs.word_id"
        " WHERE rs.mastered=1 AND w.deck_id=?", (db._deck_id("zhuanshengben"),)).fetchone()[0])
    _safe("grammar", lambda: sum(c for _s, c in db.grammar_seen_map().values()))
    _safe("wrong", lambda: db._query(
        "SELECT COUNT(*) FROM wrong_questions WHERE mastered=1").fetchone()[0])

    def _ps():
        ps = db.practice_stats_all()
        # 注意: dict.get(k, 0) 在键存在但值为 None 时返回 None, 所以统一用 or 0
        stats["read"] = (ps.get("reading") or {}).get("correct") or 0
        stats["cloze"] = ((ps.get("banked") or {}).get("correct") or 0) \
            + ((ps.get("cloze") or {}).get("correct") or 0)
        stats["self"] = ((ps.get("translation") or {}).get("selfcheck") or 0) \
            + ((ps.get("writing") or {}).get("selfcheck") or 0) \
            + ((ps.get("saq") or {}).get("selfcheck") or 0)
        stats["total"] = sum(((v or {}).get("correct") or 0) + ((v or {}).get("wrong") or 0)
                             for v in ps.values())
    _safe("total", _ps)
    stages_out = []
    for s in STAGES:
        g = _stage_goal(s["id"])
        cur = stats.get(g["metric"]) or 0   # 注意: get(k,0) 对 None 值无效, 必须 or 0
        stages_out.append({
            "id": s["id"], "title": s["title"],
            "metric": g["metric"], "cur": cur, "need": g["need"],
            "unit": g["unit"], "done": cur >= g["need"],
            "progress": min(1.0, cur / g["need"]) if g["need"] else 0.0,
        })
    return {"stages": stages_out, "stats": stats}


# 诊断题：3 词汇 + 4 语法 + 3 阅读/综合（从内置题库稳定抽取）
DIAG = [
    {"no": 1, "q": "The teacher told us that practice ______ perfect.", "opts": {"A": "makes", "B": "made", "C": "make", "D": "making"}, "ans": "A", "cat": "语法·时态", "why": "谚语用一般现在时，主语 practice 单数。"},
    {"no": 2, "q": "He is good ______ playing basketball.", "opts": {"A": "in", "B": "on", "C": "at", "D": "for"}, "ans": "C", "cat": "固定搭配", "why": "be good at 擅长。"},
    {"no": 3, "q": "If I ______ you, I would study harder.", "opts": {"A": "am", "B": "was", "C": "were", "D": "be"}, "ans": "C", "cat": "虚拟语气", "why": "与现在相反的虚拟，be 一律用 were。"},
    {"no": 4, "q": "She ______ in Hangzhou since 2020.", "opts": {"A": "lived", "B": "has lived", "C": "is living", "D": "lives"}, "ans": "B", "cat": "时态", "why": "since + 时间点，主句用现在完成时。"},
    {"no": 5, "q": "The book ______ I bought yesterday is very interesting.", "opts": {"A": "who", "B": "where", "C": "which", "D": "whose"}, "ans": "C", "cat": "定语从句", "why": "指物作宾语用 which/that。"},
    {"no": 6, "q": "______ the weather is fine, we will go to the park.", "opts": {"A": "Although", "B": "If", "C": "Because", "D": "Unless"}, "ans": "B", "cat": "状语从句", "why": "if 表条件；although 让步。"},
    {"no": 7, "q": "Please ______ the lights before you leave.", "opts": {"A": "turn on", "B": "turn up", "C": "turn off", "D": "turn over"}, "ans": "C", "cat": "短语动词", "why": "离开前关灯用 turn off。"},
    {"no": 8, "q": "—Could you tell me ______ the station is? —It's over there.", "opts": {"A": "what", "B": "where", "C": "which", "D": "that"}, "ans": "B", "cat": "宾语从句", "why": "缺地点状语用 where。"},
    {"no": 9, "q": "The ______ of the city is about three million.", "opts": {"A": "people", "B": "population", "C": "person", "D": "public"}, "ans": "B", "cat": "词义辨析", "why": "人口用 population。"},
    {"no": 10, "q": "He ______ his keys and can't find them anywhere.", "opts": {"A": "loses", "B": "lost", "C": "has lost", "D": "had lost"}, "ans": "C", "cat": "时态", "why": "丢了影响现在（找不到），用现在完成时。"},
]


class DiagResult(BaseModel):
    answers: dict  # {no(str): choice}


def _stage_for_score(correct: int) -> dict:
    """正确数 0-10 -> 起始阶段（46 分起步，单调递增，不跳阶段）。

    修复：原来 7-8 题直接跳到 L5，L4（词组弹药）永远分不到；
    满分也只到 L6，L7（翻译+写作）分不到。现在每档对应一个阶段。
    L8（真题冲刺）是终点，靠打卡升段到达，不作为诊断起点。
    """
    if correct <= 2:
        return STAGES[0]   # L1 音标地基
    if correct <= 4:
        return STAGES[1]   # L2 核心词
    if correct <= 6:
        return STAGES[2]   # L3 语法
    if correct <= 7:
        return STAGES[3]   # L4 词组弹药
    if correct <= 8:
        return STAGES[4]   # L5 阅读
    if correct <= 9:
        return STAGES[5]   # L6 完形
    return STAGES[6]       # L7 翻译+写作


@router.get("/stages")
def get_stages():
    return {"stages": STAGES, "total_score": 150}


@router.get("/diagnostic")
def get_diagnostic():
    return {"questions": [
        {"no": q["no"], "question": q["q"], "options": q["opts"], "category": q["cat"]}
        for q in DIAG]}


@router.post("/diagnostic/result")
def diag_result(body: DiagResult):
    correct = 0
    wrong = []
    for q in DIAG:
        no = str(q["no"])
        if body.answers.get(no) == q["ans"]:
            correct += 1
        else:
            wrong.append({"no": q["no"], "category": q["cat"], "why": q["why"]})
    stage = _stage_for_score(correct)
    return {
        "correct": correct, "total": len(DIAG), "stage": stage,
        "wrong": wrong,
        "message": (
            f"10 题答对 {correct} 题。你的起点在「{stage['title']}」阶段，"
            f"预计当前水平 {stage['score_from']} 分左右。别慌，按路径一步步来，"
            f"先从 {stage['quest']} 开始。"),
    }
