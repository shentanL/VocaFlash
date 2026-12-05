# -*- coding: utf-8 -*-
"""AI 讲解 API（DeepSeek）：单词/语法/错题 ADHD 友好讲解。"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.ai_tutor import AITutorService

router = APIRouter(prefix="/api/ai", tags=["ai"])


def _svc(request: Request) -> AITutorService:
    svc = getattr(request.app.state, "ai_tutor", None)
    if svc is None:
        svc = AITutorService()
        request.app.state.ai_tutor = svc
    return svc


class WordExplain(BaseModel):
    word: str
    phonetic: str = ""
    meaning: str = ""


class GrammarExplain(BaseModel):
    topic: str
    context: str = ""
    # S6 AI 追问风格: "" 标准讲解 / plain 大白话 / example 生活例句 / compare 易混对比
    style: str = Field(default="", pattern="^(|plain|example|compare)$")


class WrongExplain(BaseModel):
    question: str
    options: dict | None = None
    your_answer: str = ""
    correct_answer: str = ""


class EssayReview(BaseModel):
    essay: str
    prompt: str = ""


class JudgeAnswer(BaseModel):
    stem: str
    options: dict | None = None
    answer: str
    qtype: str = ""


class SentenceJudge(BaseModel):
    cn: str = ""
    en: str
    reference: str = ""
    topic: str = ""


@router.get("/status")
def status(request: Request):
    svc = _svc(request)
    return {"configured": svc.configured}


@router.post("/explain/word")
def explain_word(body: WordExplain, request: Request):
    if not body.word.strip():
        raise HTTPException(400, "单词不能为空")
    return _svc(request).explain_word(body.word.strip(), body.phonetic, body.meaning)


@router.post("/explain/grammar")
def explain_grammar(body: GrammarExplain, request: Request):
    if not body.topic.strip():
        raise HTTPException(400, "缺少讲解主题")
    return _svc(request).explain_grammar(body.topic.strip(), body.context, body.style)


@router.post("/explain/wrong")
def explain_wrong(body: WrongExplain, request: Request):
    if not body.question.strip():
        raise HTTPException(400, "题目不能为空")
    return _svc(request).explain_wrong(body.question.strip(), body.options,
                                       body.your_answer, body.correct_answer)


@router.post("/essay/review")
def essay_review(body: EssayReview, request: Request):
    """?????DeepSeek ?????? + ???? Key ?????/?????"""
    if not body.essay.strip():
        raise HTTPException(400, "作文不能为空")
    return _svc(request).review_essay(body.essay.strip(), body.prompt)


@router.post("/sentence/judge")
def sentence_judge(body: SentenceJudge, request: Request):
    """教程造句引导批改: 判句/纠错/示范(带 AI 缺失降级)。"""
    if not body.en.strip():
        raise HTTPException(400, "先写一句再批改")
    if not body.cn.strip() and not body.reference.strip():
        raise HTTPException(400, "缺少造句提示")
    return _svc(request).judge_sentence(body.cn.strip(), body.en.strip(),
                                        body.reference.strip(), body.topic.strip())


@router.post("/judge")
def judge_answer(body: JudgeAnswer, request: Request):
    """无官方答案的题：AI 判分（2026-11-26）。

    不产生「官方答案」语义：AI 只给 verdict + 理由 + 建议，
    不可用时返回 source=local + verdict=unknown，前端如实提示。
    """
    if not body.stem.strip() or not body.answer.strip():
        raise HTTPException(400, "缺少题干或作答内容")
    return _svc(request).judge_answer(body.stem.strip(), body.options,
                                      body.answer.strip(), body.qtype)
