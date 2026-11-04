# -*- coding: utf-8 -*-
import sys, tempfile
from pathlib import Path
sys.path.insert(0, '.')
from datetime import date
from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False); tmp.close()
db = VocabDB(tmp.name)
db.import_all_levels()
svc = StudyService(db, today_fn=lambda: date(2026, 8, 12))

# 主会话：答错 2 个词
s1 = svc.start_session("zhongkao", SessionType.NORMAL)
weak_ids = []
for c in s1["cards"][:2]:
    r = svc.answer(s1["session_id"], c["word_id"], 1)  # 答错
    weak_ids.append(c["word_id"])
print("main done:", r.get("session_done"), "weak ids:", weak_ids)
f1 = svc.finish_session(s1["session_id"])
print("main finish OK:", f1["total"])

# 重练错词
try:
    w = svc.start_weak_session(weak_ids)
    print("weak session:", w["session_id"], "cards:", len(w["cards"]))
except Exception as e:
    print("WEAK START ERROR:", repr(e)); raise SystemExit

# 全部答完（模拟用户操作：对/错混合）
for i, c in enumerate(w["cards"]):
    q = 5 if i % 2 == 0 else 1
    try:
        r = svc.answer(w["session_id"], c["word_id"], q)
        print("  answer", c["word_id"], "q", q, "-> correct", r["correct"], "done", r["session_done"])
    except Exception as e:
        print("  WEAK ANSWER ERROR at", c["word_id"], ":", repr(e)); raise SystemExit

# finish
try:
    f2 = svc.finish_session(w["session_id"])
    print("weak finish OK:", f2)
except Exception as e:
    print("WEAK FINISH ERROR:", repr(e))

db.close()
Path(tmp.name).unlink(missing_ok=True)
