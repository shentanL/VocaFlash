# -*- coding: utf-8 -*-
"""回归测试: 统计表当日累计(UPSERT 修复)。

历史 bug: record_practice_answer/record_selfcheck/record_speak_attempt 用分号拼接
两条 SQL 传单次 execute —— Python 3.11 sqlite3 禁止多语句,抛 ProgrammingError
被调用方 except 吞掉 → practice_stats/speak_stats 静默 0 行,学习路径 L5-L8
量化通关数据全丢。修复: 单条 UPSERT + 表唯一索引(qtype,date)/(date)。

断言:
1. 同日多次答题累计为单行,不插入新行(防膨胀)
2. correct/wrong/selfcheck 各列独立累计
3. speak 同日累计单行
"""
import os
import sqlite3
import tempfile
import unittest

from app.db import VocabDB


class PracticeStatsUpsertTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = VocabDB(self.path)

    def tearDown(self):
        self.db.close()
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def _rows(self, table):
        conn = sqlite3.connect(self.path)
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        conn.close()
        return rows

    def test_practice_answer_same_day_accumulates_single_row(self):
        self.db.record_practice_answer("reading", True)
        self.db.record_practice_answer("reading", False)
        self.db.record_practice_answer("reading", True)
        stats = self.db.practice_stats_all()
        self.assertEqual(stats["reading"]["correct"], 2)
        self.assertEqual(stats["reading"]["wrong"], 1)
        # 同日同 qtype 只应有一行(唯一索引 qtype+date),防行膨胀
        self.assertEqual(len(self._rows("practice_stats")), 1)

    def test_selfcheck_accumulates_independent_column(self):
        self.db.record_selfcheck("translation")
        self.db.record_selfcheck("translation")
        self.db.record_practice_answer("reading", True)
        stats = self.db.practice_stats_all()
        self.assertEqual(stats["translation"]["selfcheck"], 2)
        self.assertEqual(stats["reading"]["correct"], 1)
        self.assertEqual(len(self._rows("practice_stats")), 2)

    def test_speak_attempt_same_day_single_row(self):
        self.db.record_speak_attempt()
        self.db.record_speak_attempt()
        self.db.record_speak_attempt()
        self.assertEqual(self.db.speak_attempts_total(), 3)
        self.assertEqual(len(self._rows("speak_stats")), 1)

    def test_multi_day_rows_keep_separate(self):
        # 隔天记录应分行(手动插一条昨天的,再记今天)
        conn = sqlite3.connect(self.path)
        conn.execute(
            "INSERT INTO practice_stats(qtype, correct, date) VALUES('reading', 5, '2020-01-01')")
        conn.commit()
        conn.close()
        self.db.record_practice_answer("reading", True)
        stats = self.db.practice_stats_all()
        self.assertEqual(stats["reading"]["correct"], 6)
        self.assertEqual(len(self._rows("practice_stats")), 2)


if __name__ == "__main__":
    unittest.main()
