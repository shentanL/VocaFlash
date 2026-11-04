# -*- coding: utf-8 -*-
import io
P = r"tests\test_study.py"
src = io.open(P, encoding="utf-8").read()
extra = '''

class TestAutoCollectNotes(unittest.TestCase):
    """打错/不认识/模糊 → 自动加入生词库；认识不收录。"""

    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
        except OSError:
            pass

    def _first_word(self, session_type, **kw):
        d = self.svc.start_session("zhuanshengben", session_type, **kw)
        c = d["cards"][0]
        return d, c

    def test_spelling_wrong_collects(self):
        d, c = self._first_word(SessionType.SPELLING)
        r = self.svc.answer(d["session_id"], c["word_id"], 3, 0, spelling="zzz")
        self.assertTrue(r["collected"])
        words, _ = self.db.collected_words(limit=200)
        w = c.get("word_secret") or c["word"]
        self.assertIn(w.lower(), [x["word"].lower() for x in words])

    def test_spelling_correct_not_collected(self):
        d, c = self._first_word(SessionType.SPELLING)
        real = c.get("word_secret") or c["word"]
        r = self.svc.answer(d["session_id"], c["word_id"], 3, 0, spelling=real)
        self.assertFalse(r["collected"])

    def test_normal_fuzzy_collects(self):
        d, c = self._first_word(SessionType.NORMAL)
        r = self.svc.answer(d["session_id"], c["word_id"], 3, 0)
        self.assertTrue(r["collected"])

    def test_normal_unknown_collects(self):
        d, c = self._first_word(SessionType.NORMAL)
        r = self.svc.answer(d["session_id"], c["word_id"], 1, 0)
        self.assertTrue(r["collected"])

    def test_normal_known_not_collected(self):
        d, c = self._first_word(SessionType.NORMAL)
        r = self.svc.answer(d["session_id"], c["word_id"], 5, 0)
        self.assertFalse(r["collected"])

    def test_collect_keeps_sm2_progress(self):
        # 已答过的词被自动收录时，不重置 SM-2（保留 n/interval）
        d, c = self._first_word(SessionType.NORMAL)
        self.svc.answer(d["session_id"], c["word_id"], 3, 0)
        rs = self.db.get_review_state(c["word_id"])
        self.assertTrue(rs["collected"])
        self.assertGreaterEqual(rs["n"], 1)

'''
assert "if __name__" in src
src = src.replace('if __name__ == "__main__":', extra + '\nif __name__ == "__main__":', 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("tests added")
