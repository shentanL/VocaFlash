"""阅读解析草稿 + 证据核验 + 错因记录测试（2026-12-05）。"""
from __future__ import annotations

import json

import pytest

from app.core import reading_tutor as rt
from app.db import VocabDB


@pytest.fixture()
def db(tmp_path):
    return VocabDB(str(tmp_path / "t.db"))


class _FakeAI:
    configured = True
    payload = {}

    def _chat(self, prompt, max_tokens=1200, temperature=0.2):
        return json.dumps(_FakeAI.payload, ensure_ascii=False)


def _first_question():
    secs = rt.ab._exam_sections()
    for pid, sec in enumerate(secs):
        for q in sec.get("questions") or []:
            if q.get("options") and q.get("answer") and sec.get("passage"):
                return pid, sec, q
    raise AssertionError("没有可用阅读题")


def test_verify_evidence():
    sec = _first_question()[1]
    passage = sec["passage"]
    assert rt.verify_evidence(passage, passage[10:80])
    assert not rt.verify_evidence(passage, "这句话绝对不在原文里面出现")


def test_generate_marks_ai_draft_when_evidence_matches(db, monkeypatch):
    pid, sec, q = _first_question()
    _FakeAI.payload = {"evidence": sec["passage"][5:70],
                       "analysis": "根据原文……",
                       "wrong_options": [{"key": "A", "why": "偷换概念"}],
                       "causes": ["细节定位错"]}
    monkeypatch.setattr(rt, "AITutorService", lambda: _FakeAI())
    res = rt.generate_explanation(db, pid, q["no"])
    assert res["status"] == "ai_draft" and res["evidence_verified"] is True
    saved = db.reading_explanation_get(pid, q["no"])
    assert saved["status"] == "ai_draft" and saved["analysis"] == "根据原文……"
    again = rt.generate_explanation(db, pid, q["no"])
    assert again["cached"] is True


def test_generate_degrades_when_evidence_missing(db, monkeypatch):
    pid, sec, q = _first_question()
    _FakeAI.payload = {"evidence": "编造的原文证据，不在文章里出现",
                       "analysis": "推测……", "wrong_options": [], "causes": []}
    monkeypatch.setattr(rt, "AITutorService", lambda: _FakeAI())
    res = rt.generate_explanation(db, pid, q["no"], force=True)
    assert res["status"] == "ai_unverified" and res["evidence_verified"] is False


def test_generate_without_ai_key_raises(db, monkeypatch):
    pid, sec, q = _first_question()
    class _NoKey:
        configured = False
    monkeypatch.setattr(rt, "AITutorService", lambda: _NoKey())
    with pytest.raises(RuntimeError):
        rt.generate_explanation(db, pid, q["no"], force=True)


def test_causes_whitelist_and_save(db):
    pid = 0
    res = rt.submit_with_causes(db, pid, 1, "A", ["词汇不认识", "不存在的错因", "推理过度"])
    assert res["causes"] == ["词汇不认识", "推理过度"]
    stats = db.reading_cause_summary()
    assert stats and json.loads(stats[0]["causes"]) == ["词汇不认识", "推理过度"]
