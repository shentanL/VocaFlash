# -*- coding: utf-8 -*-
p = r'backend/app/db.py'
t = open(p, encoding='utf-8').read()
# 在 record_grammar_answer 后插入新方法
old = '''    def upsert_daily_stats(self, date_str: str, new: int = 0, review: int = 0,
                           correct: int = 0, wrong: int = 0, seconds: int = 0):'''
new = '''    def record_practice_answer(self, qtype: str, correct: bool):
        """真题作答落库：阅读/完形/选词/七选五等计 correct/wrong。"""
        col = "correct" if correct else "wrong"
        self._exec(
            f"INSERT INTO practice_stats(qtype, {col}, date) VALUES(?,1,date('now','localtime'))"
            " ON CONFLICT DO NOTHING;"
            "UPDATE practice_stats SET {col}={col}+1 WHERE qtype=? AND date=date('now','localtime');".replace("{col}", col),
            (qtype, qtype))

    def record_selfcheck(self, qtype: str):
        """翻译/写作/篇章问答自评完成次数。"""
        self._exec(
            "INSERT INTO practice_stats(qtype, selfcheck, date) VALUES(?,1,date('now','localtime'))"
            " ON CONFLICT DO NOTHING;"
            "UPDATE practice_stats SET selfcheck=selfcheck+1 WHERE qtype=? AND date=date('now','localtime');",
            (qtype, qtype))

    def practice_stats_all(self) -> dict:
        """累计各题型作答统计：{qtype: {correct, wrong, selfcheck}}。"""
        out = {}
        for r in self._query("SELECT qtype, SUM(correct), SUM(wrong), SUM(selfcheck) FROM practice_stats GROUP BY qtype"):
            out[r[0]] = {"correct": r[1] or 0, "wrong": r[2] or 0, "selfcheck": r[3] or 0}
        return out

    def record_speak_attempt(self):
        self._exec("INSERT INTO speak_stats(attempts, date) VALUES(1, date('now','localtime'))"
                   " ON CONFLICT DO NOTHING;"
                   "UPDATE speak_stats SET attempts=attempts+1 WHERE date=date('now','localtime');")

    def speak_attempts_total(self) -> int:
        r = self._query("SELECT COALESCE(SUM(attempts),0) FROM speak_stats")
        return r[0][0] if r else 0

    def upsert_daily_stats(self, date_str: str, new: int = 0, review: int = 0,
                           correct: int = 0, wrong: int = 0, seconds: int = 0):'''
assert old in t
t = t.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(t)
print('db methods added')
