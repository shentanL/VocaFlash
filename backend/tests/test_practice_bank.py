"""练习题库完整性守门测试（2026-12-05 补齐后新增）。

锁死四条不变量，防止后续改动把题库重新弄残：
1. 语法题：每题都有答案与 >=2 个选项；不存在完全重复题。
2. 教程配套练习已合并进语法题库（>=100 题）。
3. 真题选择题：有选项的题必须有答案，且选项 >=2。
4. 修复过的小节能真正开练（2023 吉林词汇题、2022 浙江新迈阅读题）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.core.practice import PracticeService

DATA = Path(__file__).resolve().parent.parent / "app" / "data"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())[:100]


@pytest.fixture(scope="module")
def grammar() -> list[dict]:
    return json.loads((DATA / "grammar_bank.json").read_text(encoding="utf-8"))["questions"]


@pytest.fixture(scope="module")
def exams() -> list[dict]:
    return json.loads((DATA / "exam_bank.json").read_text(encoding="utf-8"))


class TestGrammarBank:
    def test_every_question_answerable(self, grammar):
        bad = [q.get("question") for q in grammar
               if not q.get("answer") or len(q.get("options") or {}) < 2]
        assert not bad, f"不可判题: {bad[:3]}"

    def test_no_exact_duplicates(self, grammar):
        seen = set()
        for q in grammar:
            key = (_norm(q.get("question", "")),
                   tuple(sorted((q.get("options") or {}).items())),
                   str(q.get("answer")))
            assert key not in seen, f"重复题: {q.get('question')}"
            seen.add(key)

    def test_tutorial_exercises_merged(self, grammar):
        merged = [q for q in grammar if q.get("origin") == "tutorial_exercises"]
        assert len(merged) >= 100, f"教程配套题只合并了 {len(merged)} 道"
        assert all(q.get("explanation") for q in merged[:20])

    def test_category_counts_cover_pool(self):
        svc = PracticeService()
        status = svc.grammar_status()
        assert status["total"]["total"] >= 1150
        assert len(status["categories"]) >= 25


class TestExamBank:
    def test_choice_questions_have_answer_and_options(self, exams):
        bad = []
        for book in exams:
            for sec in book.get("sections", []):
                for q in sec.get("questions") or []:
                    opts = q.get("options") or {}
                    if opts and (len(opts) < 2 or not q.get("answer")):
                        bad.append((book["source"], sec.get("type"), q.get("no")))
        assert not bad, f"残缺题: {bad[:5]}"

    def test_shared_option_sections_keep_answers(self, exams):
        """七选五/选词填空：非空答案必须落在选项池内；缺选项的题标注不可用而非留错答案。"""
        bad = []
        for book in exams:
            for sec in book.get("sections", []):
                pool = {o.get("key") for o in (sec.get("options") or [])}
                if not pool:
                    continue
                for q in sec.get("questions") or []:
                    if q.get("answer") and q["answer"] not in pool:
                        bad.append((book["source"], q.get("no"), q["answer"]))
        assert not bad, f"答案不在选项池: {bad[:5]}"

    def test_pooled_sections_serve_only_answerable(self, exams):
        """池化小节开练时，服务端只发答案可判的题，并如实返回 skipped 数。"""
        svc = PracticeService()
        for book in exams:
            for sec in book.get("sections", []):
                pool = {o.get("key") for o in (sec.get("options") or [])}
                if not pool or not any(q.get("answer") in pool for q in sec.get("questions") or []):
                    continue
                res = svc.start_exam(book["source"], section_id=f"{book['source']}__{book['sections'].index(sec)}")
                assert res["total"] >= 1
                assert res["skipped"] == len(sec["questions"]) - res["total"]
                for q in res["questions"]:
                    assert q["answer"] in q["options"], (book["source"], q["no"])

    def test_repaired_sections_start(self):
        svc = PracticeService()
        exams = svc.list_exams()
        for source, sid in (("2023_吉林_5", None), ("2022_浙江_新迈", None)):
            book = next(e for e in exams if e["source"] == source)
            sections = [s for s in book["sections"] if s["has_answer"]]
            assert sections, f"{source} 无可用小节"
            res = svc.start_exam(source=source, section_id=sections[0]["section_id"])
            assert res["total"] > 0
            assert all(q.get("options") for q in res["questions"])
