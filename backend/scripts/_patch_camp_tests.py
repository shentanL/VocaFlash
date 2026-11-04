# -*- coding: utf-8 -*-
import io
P = r"tests\test_study.py"
src = io.open(P, encoding="utf-8").read()
extra = '''

class TestCampaignCoreWords(unittest.TestCase):
    """热血打字：闯关/无尽词库 = 浙江专升本核心词汇（core 层），12 关全部。"""

    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
        except OSError:
            pass

    def test_campaign_all_levels_core(self):
        from app.vocab_features import tier_of
        from app.core.study import CAMP_COUNTS
        for lv in (1, 3, 6, 9, 12):
            d = self.svc.start_session("zhuanshengben", SessionType.SPELLING, campaign_level=lv)
            self.assertEqual(len(d["cards"]), CAMP_COUNTS[lv - 1])
            for c in d["cards"]:
                w = c.get("word_secret") or c["word"]
                self.assertTrue(w)
                self.assertEqual(tier_of(w), "core", (lv, w))

    def test_campaign_difficulty_progression(self):
        # 关卡越靠后，平均词长应更长（由易到难）
        d1 = self.svc.start_session("zhuanshengben", SessionType.SPELLING, campaign_level=1)
        d12 = self.svc.start_session("zhuanshengben", SessionType.SPELLING, campaign_level=12)
        w1 = [c.get("word_secret") or c["word"] for c in d1["cards"]]
        w12 = [c.get("word_secret") or c["word"] for c in d12["cards"]]
        self.assertLess(sum(len(w) for w in w1) / len(w1),
                        sum(len(w) for w in w12) / len(w12))

    def test_endless_uses_core(self):
        from app.vocab_features import tier_of
        d = self.svc.start_session("zhuanshengben", SessionType.SPELLING, endless_wave=0)
        self.assertTrue(d["cards"])
        for c in d["cards"]:
            w = c.get("word_secret") or c["word"]
            self.assertEqual(tier_of(w), "core", w)

'''
assert "if __name__" in src
src = src.replace('if __name__ == "__main__":', extra + '\nif __name__ == "__main__":', 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("tests added")
