# -*- coding: utf-8 -*-
"""为历史「首次学会」的词补建 24H/7D/30D 延迟验证（幂等，只写新表）。

依据：session_answers 中 event_type='first_learn' 的最早答题时间。
不会修改任何学习记录/FSRS 数据。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import VocabDB  # noqa: E402

db = VocabDB(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "vocabflash.db"))
rows = db._query("""
    SELECT a.word_id, MIN(a.answered_at) FROM session_answers a
    WHERE a.event_type='first_learn' AND a.answered_at<>''
    GROUP BY a.word_id
""")
n = 0
for wid, ts in rows:
    db.schedule_delayed(wid, ts)
    n += 1
print("补建词数:", n, "| 延迟测试行:", db._query("SELECT COUNT(*) FROM delayed_tests")[0][0])
print("待测(已到期):", len(db.delayed_pending(10 ** 6)))
