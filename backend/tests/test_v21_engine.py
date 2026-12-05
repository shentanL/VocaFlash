# -*- coding: utf-8 -*-
"""V2.1 抽词引擎测试（2026-12-05）。

覆盖：统一配额、风险分档排序、图片不跨难度层、热身不挤高危、回访平衡、
睡前回退、生词本退出、选择原因、质量指标样本保护。
"""
import tempfile
import unittest
from datetime import date, timedelta

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType
from app.core.quota import calculate_session_quota
from app.core.eligibility import classify, admission
from app.core.selection_metrics import selection_quality

TODAY = date(2026, 12, 5)


def make_db():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    return db


class TestQuotaV21(unittest.TestCase):
    def setUp(self):
        self.db = make_db()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def test_new_words_cumulative(self):
        q = calculate_session_quota("zhuanshengben", SessionType.NORMAL,
                                    today_new_count=30, new_pool_remaining=100,
                                    due_pool_remaining=100, learned=1000)
        self.assertEqual(q.session_new_quota, 0)
        self.assertEqual(q.session_review_quota, 50)

    def test_round_total(self):
        q = calculate_session_quota("zhuanshengben", SessionType.NORMAL,
                                    today_new_count=0, new_pool_remaining=100,
                                    due_pool_remaining=100, learned=1000)
        self.assertEqual((q.session_new_quota, q.session_review_quota), (30, 20))
        self.assertEqual(q.session_new_quota + q.session_review_quota, 50)
        q2 = calculate_session_quota("zhongkao", SessionType.NORMAL,
                                     today_new_count=0, new_pool_remaining=1000,
                                     due_pool_remaining=1000, learned=1000)
        self.assertEqual(q2.session_new_quota + q2.session_review_quota, 100)

    def test_cooldown_single_effect(self):
        q = calculate_session_quota("zhuanshengben", SessionType.NORMAL,
                                    new_pool_remaining=100, due_pool_remaining=100,
                                    learned=1000, flow=__import__(
                                        "app.core.scheduler", fromlist=["FlowState"]).FlowState.COOLDOWN)
        self.assertEqual(q.session_new_quota, 2)
        self.assertEqual(q.flow_adjustment, -28)
        self.assertEqual(q.session_new_quota + q.session_review_quota, 50)

    def test_boost_never_breaks_daily_cap(self):
        from app.core.scheduler import FlowState
        q = calculate_session_quota("zhuanshengben", SessionType.NORMAL,
                                    new_pool_remaining=100, due_pool_remaining=100,
                                    learned=1000, flow=FlowState.BOOST)
        self.assertLessEqual(q.session_new_quota, q.daily_new_target - q.today_new_completed)


class TestOrderingV21(unittest.TestCase):
    def setUp(self):
        self.db = make_db()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def test_risk_band_beats_frequency(self):
        """高危低频率必须排在中风险高频率之前（频率不得倒挂风险）。"""
        cards = [
            {"id": 1, "word": "riskword", "_risk": 0.4, "_freq": 0, "_days": 30},
            {"id": 2, "word": "freqword", "_risk": 0.6, "_freq": 200, "_days": 3},
            {"id": 3, "word": "safeword", "_risk": 0.95, "_freq": 200, "_days": 1},
        ]
        out = self.svc._order_review_cards([dict(c) for c in cards], "2026-12-05")
        self.assertEqual(out[0]["id"], 1, [c["word"] for c in out])

    def test_image_never_crosses_tier(self):
        basic = {"id": 11, "word": "cat", "_risk": 0.9, "_freq": 1, "_days": 1}
        adv = {"id": 12, "word": "counterrevolutionary", "_risk": 0.9, "_freq": 1, "_days": 1}
        # 伪造：advanced 有图、basic 无图
        self.svc._image_ids = lambda cards: {12}
        out = self.svc._new_block_order([basic, adv])
        self.assertEqual(out[0]["word"], "cat", "低难度无图词必须排在高级有图词前")

    def test_recall_mastered_share_cap(self):
        did = self.db._deck_id("zhongkao")
        rows = self.db._query("SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 8", (did,))
        for i, (wid,) in enumerate(rows):
            self.db.upsert_review_state(
                wid, 5, 30, 2.5, TODAY.isoformat(), 5, 0, 1 if i < 4 else 0,
                stability=30.0, last_review=(TODAY - timedelta(days=60)).isoformat(), reps=5,
                mastery_state="long_term" if i < 4 else "learning", mastery_src="fsrs")
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        rec = [c for c in out["cards"] if c.get("is_recall")]
        self.assertGreater(len(rec), 0)
        quota = out["plan"].get("recall_words") or 0
        mastered = sum(1 for c in rec
                       if (self.db.get_review_state(c["word_id"]) or {}).get("mastered"))
        self.assertLessEqual(mastered, max(1, (quota + 1) // 2),
                             f"已掌握回访占比过高: {mastered}/{quota}")


class TestModeV21(unittest.TestCase):
    def setUp(self):
        self.db = make_db()
        self.svc = StudyService(self.db, today_fn=lambda: TODAY)

    def test_bedtime_fallback_to_due(self):
        did = self.db._deck_id("zhongkao")
        wid = self.db._query("SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 1", (did,))[0][0]
        self.db.upsert_review_state(wid, 3, 2, 2.5, TODAY.isoformat(), 1, 0, 0,
                                    stability=2.0, last_review=(TODAY - timedelta(days=5)).isoformat(),
                                    reps=3, mastery_state="learning", mastery_src="fsrs")
        out = self.svc.start_bedtime_session("zhongkao")
        self.assertIn(out.get("source_kind"), ("stubborn", "due_fallback"))
        if out.get("source_kind") == "due_fallback":
            self.assertGreater(out["card_count"], 0)

    def test_collected_release_on_long_term(self):
        did = self.db._deck_id("zhongkao")
        wid = self.db._query("SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 1", (did,))[0][0]
        self.db.upsert_review_state(wid, 5, 30, 2.5, TODAY.isoformat(), 5, 0, 1,
                                    stability=50.0, last_review=(TODAY - timedelta(days=30)).isoformat(),
                                    reps=5, mastery_state="long_term", mastery_src="fsrs")
        self.db._execute("UPDATE review_state SET collected=1 WHERE word_id=?", (wid,))
        sid = self.svc.start_session("zhongkao", SessionType.NORMAL)["session_id"]
        self.svc.answer(sid, wid, 5, 800)
        st = self.db.get_review_state(wid)
        self.assertEqual(st["collected"], 0, "长期掌握后应自动退出顽固词队列")

    def test_selection_reason_present(self):
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        reasons = [c.get("selection_reason") for c in out["cards"][:5]]
        self.assertTrue(all(reasons), reasons)
        sid = out["session_id"]
        wid = out["cards"][0]["word_id"]
        self.assertTrue(self.db.card_reason(sid, wid))

    def test_recall_does_not_take_first_two(self):
        """V2.1：回访卡不得占据前 2 张（前 2 张必须留给最高风险到期词）。"""
        did = self.db._deck_id("zhongkao")
        rows = self.db._query("SELECT id FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 12", (did,))
        # 6 个到期词 + 6 个 60 天未见的回访词
        for i, (wid,) in enumerate(rows):
            mask = i < 6
            self.db.upsert_review_state(
                wid, 3, 5, 2.5,
                (TODAY - timedelta(days=2)).isoformat() if mask else (TODAY + timedelta(days=5)).isoformat(),
                1, 0, 0, stability=3.0,
                last_review=(TODAY - timedelta(days=3 if mask else 60)).isoformat(),
                reps=3, mastery_state="learning", mastery_src="fsrs")
        out = self.svc.start_session("zhongkao", SessionType.NORMAL)
        head = out["cards"][:2]
        self.assertTrue(all(not c.get("is_recall") for c in head),
                        [c.get("selection_reason") for c in head])

    def test_cluster_defer_cap(self):
        """语义簇冲突最多后移 3 次，不会因为同簇而无法成卷。"""
        from unittest.mock import patch
        words = ["cluster%d" % i for i in range(12)]
        cards = [{"id": 930000 + i, "word": w, "_risk": 0.9, "_freq": 0, "_days": 1}
                 for i, w in enumerate(words)]
        with patch("app.core.study._clusters_of",
                   lambda w: frozenset({"same"}) if (w or "").startswith("cluster") else frozenset()):
            out = self.svc._order_review_cards([dict(c) for c in cards], "2026-12-05")
        self.assertEqual(len(out), 12)

    def test_explain_and_candidates(self):
        did = self.db._deck_id("zhongkao")
        wid, w = self.db._query("SELECT id, word FROM words WHERE deck_id=? AND length(word)>=4 LIMIT 1", (did,))[0]
        info = self.db.explain_candidate(did, w)
        self.assertEqual(info["word_id"], wid)
        self.assertIn("conclusion", info)
        audit = self.db.audit_candidates(did)
        self.assertEqual(sum(audit["counts"].values()), audit["total_words"])

    def test_metrics_broad_retention_present(self):
        q = selection_quality(self.db, days=30)
        self.assertIn("retention_broad", q)
        self.assertEqual([x["min_gap_days"] for x in q["retention_broad"]], [7, 21])

    def test_metrics_sample_guard(self):
        q = selection_quality(self.db, days=30)
        self.assertTrue(q["retention"][0]["insufficient"])
        self.assertIsNone(q["retention"][0]["rate"])


class TestEligibilityV21(unittest.TestCase):
    def test_three_letter_data_driven(self):
        self.assertTrue(classify("get", 151)[0])
        self.assertFalse(classify("get", 3)[0])
        self.assertFalse(classify("go", 999)[0])       # 2 字母永不放行
        self.assertEqual(admission("get", 151), "LOW_PRIORITY")
        self.assertEqual(admission("apple", 3), "ELIGIBLE")


if __name__ == "__main__":
    unittest.main()
