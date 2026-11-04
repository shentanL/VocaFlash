# -*- coding: utf-8 -*-
p = r'backend/tests/test_practice.py'
t = open(p, encoding='utf-8').read()
anchor = "    def test_zj_full_banked_session(self):"
new = '''    def test_practice_stats_landing(self):
        """真题作答落库：practice_stats 累计 correct/wrong/selfcheck。"""
        if self.svc._db is None:
            self.skipTest("无 db")
        db = self.svc._db
        db.record_practice_answer("reading", True)
        db.record_practice_answer("reading", False)
        db.record_selfcheck("translation")
        ps = db.practice_stats_all()
        self.assertEqual(ps.get("reading", {}).get("correct", 0), 1)
        self.assertEqual(ps.get("reading", {}).get("wrong", 0), 1)
        self.assertEqual(ps.get("translation", {}).get("selfcheck", 0), 1)

''' + anchor
assert anchor in t
t = t.replace(anchor, new, 1)
open(p, 'w', encoding='utf-8').write(t)
print('goal test added')
