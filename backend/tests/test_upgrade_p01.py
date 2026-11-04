# -*- coding: utf-8 -*-
"""P0/P1 升级回归测试:
- P0-2: 真题无答案节标注 + start_exam 拒开; 语法库无缺答案题(no.995 已补)
- P1-1: wrongbank.category_stats 考点聚合
- P1-5: wrong 错因 reason 存取 + list 按 reason 过滤
"""
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.core.practice import PracticeService
from app.core.wrongbank import WrongBankService
from app.db import VocabDB

DATA = Path(__file__).resolve().parent.parent / "app" / "data"


class WrongStatsReasonTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = VocabDB(self.path)
        self.svc = WrongBankService(self.db)
        self.svc.add_auto(question="Q 从句1", correct_answer="A", user_answer="B",
                          category="从句·名词性", source_desc="t")
        self.svc.add_auto(question="Q 从句2", correct_answer="A", user_answer="B",
                          category="从句·名词性", source_desc="t")
        self.svc.add_auto(question="Q 时态1", correct_answer="A", user_answer="B",
                          category="动词·时态", source_desc="t")

    def tearDown(self):
        self.db.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def test_category_stats_top(self):
        st = self.svc.category_stats()
        by = {x["category"]: x for x in st}
        self.assertEqual(by["从句·名词性"]["total"], 2)
        self.assertEqual(by["从句·名词性"]["unmastered"], 2)
        self.assertEqual(by["动词·时态"]["total"], 1)
        # 榜首 = 错最多的考点
        self.assertEqual(st[0]["category"], "从句·名词性")

    def test_reason_set_and_filter(self):
        items = self.svc.list()
        wid = items[0]["id"]
        self.assertTrue(self.svc.set_reason(wid, "grammar"))
        got = self.svc.get(wid)
        self.assertEqual(got["reason"], "grammar")
        flt = self.svc.list(reason="grammar")
        self.assertEqual(len(flt), 1)
        self.assertEqual(flt[0]["id"], wid)
        # 清除
        self.assertTrue(self.svc.set_reason(wid, ""))
        self.assertEqual(self.svc.get(wid)["reason"], "")
        self.assertEqual(len(self.svc.list(reason="grammar")), 0)

    def test_source_desc_filter(self):
        """P2-3: 真题卷错题视图 = 按 source_desc 精确过滤。"""
        self.svc.add_auto(question="Q 卷题1", correct_answer="A", user_answer="B",
                          category="Part I", source_desc="2020年浙江省卷")
        self.svc.add_auto(question="Q 卷题2", correct_answer="A", user_answer="B",
                          category="Part II", source_desc="2020年浙江省卷")
        flt = self.svc.list(source_desc="2020年浙江省卷")
        self.assertEqual(len(flt), 2)
        self.assertTrue(all(x["source_desc"] == "2020年浙江省卷" for x in flt))
        self.assertEqual(self.svc.count(source_desc="2020年浙江省卷"), 2)
        self.assertEqual(self.svc.count(source_desc="不存在"), 0)


class ExamAnswerableTest(unittest.TestCase):
    """P0-2: 真题无答案节(吉林2023无解析条目)必须被标注且拒开。"""

    def _load_exam_bank(self):
        return json.loads((DATA / "exam_bank.json").read_text(encoding="utf-8"))

    def test_no_answer_jilin_section_marked(self):
        svc = PracticeService()
        found = None
        for e in svc.list_exams():
            for s in e["sections"]:
                if s["has_answer"] is False:
                    found = (e["title"], s["title"])
                    break
            if found:
                break
        self.assertIsNotNone(found, "题库中应存在被标注的真题无答案节(吉林2023 无解析条目)")
        self.assertIn("吉林", found[0])

    def test_start_exam_rejects_no_answer_section(self):
        svc = PracticeService()
        bank = self._load_exam_bank()
        target = None
        for e in bank:
            for i, sec in enumerate(e.get("sections") or []):
                if not PracticeService._sec_answerable(sec):
                    target = (e["source"], f"{e['source']}__{i}")
                    break
            if target:
                break
        self.assertIsNotNone(target, "题库中应存在整节有选项无答案的真题")
        with self.assertRaises(ValueError):
            svc.start_exam(target[0], section_id=target[1])

    def test_grammar_bank_has_no_missing_answer(self):
        gb = json.loads((DATA / "grammar_bank.json").read_text(encoding="utf-8"))
        miss = [q for q in gb["questions"] if not q.get("answer")]
        self.assertEqual(miss, [], "语法库不应存在缺答案题(no.995 已补 D By the time)")
        q995 = next(x for x in gb["questions"] if x.get("no") == 995)
        self.assertEqual(q995["answer"], "D")


if __name__ == "__main__":
    unittest.main()
