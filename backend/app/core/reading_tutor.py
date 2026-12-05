# -*- coding: utf-8 -*-
"""阅读真题解析：AI 生成草稿 → 原文证据核验 → 标注为草稿（不冒充官方解析）。

原则：
- 没有人工审核前，状态只能是 ai_draft / ai_unverified，前端必须显示「AI 草稿」。
- 证据必须能在原文中找到（归一化后连续匹配），否则降级为 ai_unverified。
- 不缓存失败/空结果。
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from . import ability as ab
from .ai_tutor import AITutorService

CAUSES = ["词汇不认识", "词义混淆", "句法看不懂", "指代不清", "细节定位错",
          "主旨概括错", "推理过度", "干扰项误导", "时间不够"]
_MODEL = "deepseek-chat"

_PROMPT = """你是英语阅读老师。根据下面的真题原文、题目、选项和正确答案，输出严格 JSON（不要 markdown）：

{{
  "evidence": "原文中能直接支持正确答案的一句原话（必须逐字摘抄原文，不要改写）",
  "analysis": "中文解析：正确答案如何从原文推出，2-4 句",
  "wrong_options": [{{"key": "错误选项字母", "why": "为什么错（中文，一句话）"}}],
  "causes": ["从这些标签里选 1-3 个最可能的错因：{causes}"]
}}

原文：
{passage}

题目：{question}
选项：{options}
正确答案：{answer}
"""


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())


def verify_evidence(passage: str, quote: str, min_len: int = 20) -> bool:
    q = _norm(quote)
    return len(q) >= min_len and q in _norm(passage)


def _parse_json(text: str) -> dict | None:
    text = (text or "").strip()
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _question(pid: int, question_no) -> tuple[dict, dict]:
    secs = ab._exam_sections()
    if pid < 0 or pid >= len(secs):
        raise ValueError("阅读材料不存在")
    sec = secs[pid]
    q = next((x for x in sec.get("questions") or []
              if str(x.get("no")) == str(question_no)), None)
    if q is None:
        raise ValueError("题目不存在")
    return sec, q


def generate_explanation(db, pid: int, question_no, force: bool = False) -> dict:
    cached = db.reading_explanation_get(pid, question_no)
    if cached and not force:
        return {**cached, "cached": True, "disclaimer": "AI 生成草稿，未经人工审核，仅作参考。"}

    sec, q = _question(pid, question_no)
    answer = str(q.get("answer") or "").strip().upper()
    options = q.get("options") or {}
    if not answer or not options:
        raise ValueError("该题缺少答案或选项，无法生成解析")

    svc = AITutorService()
    if not svc.configured:
        raise RuntimeError("AI 未配置：请在 backend/.env 配置 DEEPSEEK_API_KEY")

    prompt = _PROMPT.format(passage=(sec.get("passage") or "")[:6000],
                            question=q.get("question", ""),
                            options=json.dumps(options, ensure_ascii=False),
                            answer=answer, causes=" / ".join(CAUSES))
    text = svc._chat(prompt, max_tokens=1200, temperature=0.2)
    data = _parse_json(text)
    if not data:
        raise RuntimeError("AI 未返回可解析的解析内容，请稍后重试")

    evidence = str(data.get("evidence") or "").strip()
    verified = verify_evidence(sec.get("passage") or "", evidence)
    status = "ai_draft" if verified else "ai_unverified"
    causes = [c for c in (data.get("causes") or []) if c in CAUSES][:3]
    wrong = data.get("wrong_options") if isinstance(data.get("wrong_options"), list) else []
    out = {
        "status": status,
        "evidence": evidence,
        "analysis": str(data.get("analysis") or "").strip(),
        "wrong_options": json.dumps(wrong, ensure_ascii=False),
        "causes": json.dumps(causes, ensure_ascii=False),
        "model": _MODEL,
    }
    db.reading_explanation_save(pid, question_no, out)
    return {**out, "cached": False,
            "evidence_verified": verified,
            "disclaimer": "AI 生成草稿，未经人工审核，仅作参考。" if verified
            else "AI 草稿：未能核验原文证据，可信度低，请以原文为准。"}


def submit_with_causes(db, pid: int, question_no, choice: str,
                       causes: list[str]) -> dict:
    """记录错因（仅错题），返回统计。"""
    picked = [c for c in (causes or []) if c in CAUSES][:3]
    if picked:
        db.reading_cause_add(pid, question_no, choice, picked)
    return {"causes": picked, "known": CAUSES}
