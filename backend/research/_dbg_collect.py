# -*- coding: utf-8 -*-
import sys, tempfile, os
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.getcwd())
from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType

tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False); tmp.close()
db = VocabDB(tmp.name); db.import_all_levels()
svc = StudyService(db)
d = svc.start_session("zhuanshengben", SessionType.NORMAL)
c = d["cards"][0]
print("first word:", c["word"], "id:", c["word_id"])
r = svc.answer(d["session_id"], c["word_id"], 3, 0)
print("answer collected flag:", r.get("collected"))
rs = db.get_review_state(c["word_id"])
print("review_state:", rs)
res = db.collect_word(c["word"], source="test")
print("collect_word res:", res)
rs2 = db.get_review_state(c["word_id"])
print("review_state after collect:", rs2)
print("collected_words:", [x["word"] for x in db.collected_words(200)[0]][:5])
db.close()
Path(tmp.name).unlink(missing_ok=True)
