# -*- coding: utf-8 -*-
"""固定搭配模块测试（2026-11 FSRS 改造）：配额 / 计划 / FSRS / 幂等 / 错题 / 统计。"""
import datetime
import os
import tempfile
import unittest

from app.core import phrases
from app.core.phrases import per_day, today_plan, review, mistakes, stats, all_cards, core_order, load_detail
from app.db import VocabDB

D0 = "2026-11-23"


class TestPhrasePerDay(unittest.TestCase):
    def test_week_progression(self):
        self.assertEqual(per_day(0), 5)
        self.assertEqual(per_day(6), 5)
        self.assertEqual(per_day(7), 6)
        self.assertEqual(per_day(13), 6)
        self.assertEqual(per_day(14), 7)
        self.assertEqual(per_day(21), 8)
        self.assertEqual(per_day(100), 8)


class TestPhraseData(unittest.TestCase):
    def test_detail_core_sets_match(self):
        """detail 与 core 去重后集合完全一致。"""
        d = set(load_detail().keys())
        c = set(core_order().keys())
        self.assertEqual(d, c)
        self.assertEqual(len(d), 496)

    def test_core_dedup_keeps_first_rank(self):
        """core500 去重后 496 条，重复项保留首次排名。"""
        order = core_order()
        self.assertEqual(len(order), 496)
        self.assertEqual(len(set(order.values())), 496)   # 名次唯一

    def test_cards_tolerate_missing_fields(self):
        """usage/diff 缺失不影响序列化。"""
        db = VocabDB(tempfile.NamedTemporaryFile(suffix=".db", delete=False).name)
        try:
            empty = [k for k, v in load_detail().items() if not v.get("usage") or not v.get("diff")]
            for ph in empty:
                c = phrases.card_for(db, ph)
                self.assertEqual(c["phrase"], ph)
                self.assertIsInstance(c["usage"], str)
        finally:
            db.close()

    def test_categories(self):
        cats = phrases.categories()
        self.assertEqual(len(cats), 4)  # 核心 496 条覆盖 5 类中的 4 类
        self.assertEqual(sum(c["count"] for c in cats), 496)

    def test_unified_taxonomy_across_all_phrase_sources(self):
        """固定搭配全库统一分类：一条短语唯一分类，三数据源分类一致。"""
        import json
        from pathlib import Path
        from app.core.phrase_taxonomy import PHRASE_CATEGORY_SET
        base = Path(__file__).resolve().parent.parent / "app" / "data"
        z = json.loads((base / "zsb_phrases.json").read_text(encoding="utf-8"))
        d = load_detail()
        core = json.loads((base / "phrase_core500.json").read_text(encoding="utf-8"))
        self.assertEqual(len(z), len({x["phrase"].lower() for x in z}))  # 无重复短语
        zmap = {x["phrase"]: x.get("cat") for x in z}
        cmap = {x["phrase"]: x.get("cat") for x in core}
        self.assertTrue(set(zmap.values()) <= PHRASE_CATEGORY_SET)
        self.assertTrue(all(v.get("cat") in PHRASE_CATEGORY_SET for v in d.values()))
        for ph, rec in d.items():
            cat = rec.get("cat")
            if ph in zmap:
                self.assertEqual(cat, zmap[ph], f"detail/zsb 分类不一致: {ph}")
            if ph in cmap:
                self.assertEqual(cat, cmap[ph], f"detail/core 分类不一致: {ph}")


class PhraseCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = VocabDB(self.tmp.name)
        self.addCleanup(self._clean)

    def _clean(self):
        self.db.close()
        os.unlink(self.tmp.name)


class TestTodayPlan(PhraseCase):
    def test_plan_first_learn_cards(self):
        plan = today_plan(self.db, D0)
        self.assertEqual(plan["per_day"], 5)
        self.assertEqual(len(plan["cards"]), 5)
        self.assertEqual(plan["due_in_plan"], 0)
        self.assertEqual(plan["new_in_plan"], 5)
        self.assertEqual(plan["remaining_due"], 0)
        for c in plan["cards"]:
            self.assertEqual(c["event_type"], "first_learn")
            self.assertTrue(c["is_formal"])

    def test_due_first_then_new(self):
        """到期短语排在前面，新词补足剩余配额。"""
        review(self.db, "make up for", 1, D0, request_id="a1")          # 到期=次日
        plan = today_plan(self.db, "2026-11-24")
        self.assertEqual(plan["due_count"], 1)
        self.assertEqual(plan["due_in_plan"], 1)
        self.assertEqual(plan["new_in_plan"], 4)
        self.assertEqual(plan["cards"][0]["phrase"], "make up for")
        self.assertEqual(plan["cards"][0]["event_type"], "review")

    def test_due_exceeds_quota(self):
        """到期数超过配额时只排配额内，剩余到期可见。"""
        for i, ph in enumerate(["make up for", "all the time", "at the same time",
                                "look forward to", "be used to doing sth", "feel like doing sth"]):
            review(self.db, ph, 1, D0, request_id="d%d" % i)
        plan = today_plan(self.db, "2026-11-24")
        self.assertEqual(plan["per_day"], 5)
        self.assertEqual(plan["due_in_plan"], 5)
        self.assertEqual(plan["remaining_due"], 1)
        self.assertEqual(plan["new_in_plan"], 0)

    def test_backlog_quota_is_capped(self):
        """WP6 A：到期 backlog 超过基础配额 4 倍时提高配额，但封顶 10。"""
        phs = list(load_detail().keys())[:35]
        for i, ph in enumerate(phs):
            review(self.db, ph, 1, D0, request_id="bq%d" % i)
        plan = today_plan(self.db, "2026-11-24")
        self.assertGreaterEqual(plan["per_day"], 6)
        self.assertLessEqual(plan["per_day"], 10)
        self.assertEqual(plan["due_in_plan"], plan["per_day"])

    def test_answered_today_not_repeated(self):
        """当天已正式评级的短语不再出现在计划里。"""
        plan = today_plan(self.db, D0)
        ph = plan["cards"][0]["phrase"]
        review(self.db, ph, 3, D0, request_id="r1")
        plan2 = today_plan(self.db, D0)
        self.assertNotIn(ph, [c["phrase"] for c in plan2["cards"]])

    def test_all_learned_no_empty_crash(self):
        """全部学完后计划返回空 cards 且字段完整（前端据此显示空状态）。"""
        for i, ph in enumerate(load_detail().keys()):
            review(self.db, ph, 4, D0, request_id="x%d" % i)
        plan = today_plan(self.db, "2026-12-31")
        self.assertEqual(plan["new_remaining"], 0)
        self.assertIsInstance(plan["cards"], list)
        self.assertEqual(plan["new_in_plan"], 0)


class TestRatingAndSchedule(PhraseCase):
    def test_first_learn_creates_fsrs_state(self):
        r = review(self.db, "make up for", 3, D0, request_id="s1")
        self.assertTrue(r["is_formal"])
        self.assertEqual(r["event_type"], "formal_review")
        st = self.db.phrase_get("make up for")
        self.assertIsNotNone(st["stability"])
        self.assertGreater(st["stability"], 0)
        self.assertGreaterEqual(r["due_date"], D0)
        self.assertEqual(r["state"], "learning")

    def test_again_earliest_hard_good_easy_order(self):
        """四档的间隔应满足 Again <= Hard <= Good <= Easy。"""
        out = {}
        for i, (ph, rating) in enumerate([("make up for", 1), ("all the time", 2),
                                          ("at the same time", 3), ("look forward to", 4)]):
            r = review(self.db, ph, rating, D0, request_id="o%d" % i)
            out[rating] = datetime.date.fromisoformat(r["due_date"])
        self.assertLessEqual(out[1], out[2])
        self.assertLessEqual(out[2], out[3])
        self.assertLessEqual(out[3], out[4])

    def test_again_goes_next_day_or_sooner(self):
        r = review(self.db, "make up for", 1, D0, request_id="ag1")
        self.assertLessEqual(datetime.date.fromisoformat(r["due_date"]),
                             datetime.date(2026, 11, 24))

    def test_same_request_id_cached(self):
        r1 = review(self.db, "make up for", 3, D0, request_id="dup")
        reps1 = self.db.phrase_get("make up for")["reps"]
        r2 = review(self.db, "make up for", 1, D0, request_id="dup")
        self.assertTrue(r2.get("cached"))
        self.assertEqual(r2["rating"], 3)                       # 返回首次结果
        self.assertEqual(self.db.phrase_get("make up for")["reps"], reps1)

    def test_second_formal_same_day_blocked(self):
        review(self.db, "make up for", 3, D0, request_id="f1")
        before = dict(self.db.phrase_get("make up for"))
        review(self.db, "make up for", 1, D0, request_id="f2")   # 未到期 → 额外练习
        after = dict(self.db.phrase_get("make up for"))
        self.assertEqual(before["due_date"], after["due_date"])
        self.assertEqual(before["stability"], after["stability"])

    def test_extra_practice_does_not_touch_fsrs(self):
        review(self.db, "make up for", 3, D0, request_id="e1")
        before = dict(self.db.phrase_get("make up for"))
        r = review(self.db, "make up for", 1, D0, request_id="e2", formal=False)
        after = dict(self.db.phrase_get("make up for"))
        self.assertEqual(r["event_type"], "extra_practice")
        for f in ("due_date", "stability", "difficulty", "fsrs_state", "fsrs_step", "lapses"):
            self.assertEqual(before[f], after[f], f)

    def test_long_term_threshold(self):
        """长期保持 = Review 态且 interval>=30；不永久移出复习。"""
        self.assertEqual(phrases.LONG_TERM_DAYS, 30)
        self.assertEqual(phrases.state_label({"fsrs_state": 2, "interval_days": 29}), "learning")
        self.assertEqual(phrases.state_label({"fsrs_state": 2, "interval_days": 30}), "long_term")
        self.assertEqual(phrases.state_label({"fsrs_state": 1, "interval_days": 99}), "learning")
        self.assertEqual(phrases.state_label(None), "unlearned")

    def test_long_term_still_due(self):
        """长期保持的短语到期后仍回到计划。"""
        review(self.db, "make up for", 4, D0, request_id="lt")
        self.db._exec("UPDATE phrase_review SET fsrs_state=2, interval_days=30, due_date='2026-11-24'"
                      " WHERE phrase='make up for'")
        self.db._commit()
        self.assertEqual(phrases.state_label(self.db.phrase_get("make up for")), "long_term")
        plan = today_plan(self.db, "2026-11-24")
        self.assertIn("make up for", [c["phrase"] for c in plan["cards"]])

    def test_again_after_long_term_reenters_learning(self):
        review(self.db, "make up for", 4, D0, request_id="lta")
        self.db._exec("UPDATE phrase_review SET fsrs_state=2, interval_days=40, due_date='2026-11-24'"
                      " WHERE phrase='make up for'")
        self.db._commit()
        r = review(self.db, "make up for", 1, "2026-11-24", request_id="ltb")
        self.assertEqual(r["state"], "learning")

    def test_no_word_state_touched(self):
        """短语学习不得修改单词 review_state / session_answers。"""
        before = len(self.db._query("SELECT * FROM review_state"))
        review(self.db, "make up for", 3, D0, request_id="iso")
        after = len(self.db._query("SELECT * FROM review_state"))
        self.assertEqual(before, after)

    def test_invalid_rating_and_phrase(self):
        self.assertIn("error", review(self.db, "make up for", 5, D0))
        self.assertIn("error", review(self.db, "make up for", 0, D0))
        self.assertIn("error", review(self.db, "not a real phrase", 3, D0))


class TestMistakes(PhraseCase):
    def test_again_in_mistakes(self):
        review(self.db, "make up for", 1, D0, request_id="m1")
        m = mistakes(self.db)
        self.assertIn("make up for", [x["phrase"] for x in m["again"]])
        self.assertEqual(m["count"], 1)

    def test_hard_separated_from_again(self):
        review(self.db, "make up for", 1, D0, request_id="h1")
        review(self.db, "all the time", 2, D0, request_id="h2")
        m = mistakes(self.db)
        self.assertEqual([x["phrase"] for x in m["again"]], ["make up for"])
        self.assertEqual([x["phrase"] for x in m["hard"]], ["all the time"])
        self.assertEqual(m["hard_count"], 1)

    def test_good_clears_mistake(self):
        review(self.db, "make up for", 1, D0, request_id="c1")
        review(self.db, "make up for", 3, D0, request_id="c2", formal=False)   # 最近一次 Good
        m = mistakes(self.db)
        self.assertNotIn("make up for", [x["phrase"] for x in m["again"]])


class TestStatsAndAll(PhraseCase):
    def test_stats_fields(self):
        review(self.db, "make up for", 3, D0, request_id="st1")
        s = stats(self.db)
        self.assertEqual(s["total_phrases"], 496)
        self.assertEqual(s["learned"], 1)
        self.assertEqual(s["unlearned"], 495)
        self.assertEqual(s["learning"], 1)
        self.assertEqual(s["long_term"], 0)
        self.assertEqual(s["long_term_threshold_days"], 30)

    def test_all_cards_is_extra_practice(self):
        d = all_cards(self.db)
        self.assertEqual(d["count"], 496)
        self.assertEqual(d["mode"], "extra_practice")
        self.assertFalse(d["cards"][0]["is_formal"])

    def test_all_cards_filter_by_cat(self):
        d = all_cards(self.db, cat="固定句式")
        self.assertGreater(d["count"], 0)
        for c in d["cards"]:
            self.assertEqual(c["cat"], "固定句式")

    def test_done_is_idempotent(self):
        self.db.mark_phrase_done("2026-11-23")
        n1 = self.db.phrase_done_count()
        self.db.mark_phrase_done("2026-11-23")
        self.assertEqual(self.db.phrase_done_count(), n1)


if __name__ == "__main__":
    unittest.main()
