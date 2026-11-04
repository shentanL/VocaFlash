# -*- coding: utf-8 -*-
"""学习会话引擎测试：会话编排、SM-2 落库、心流调节、打卡统计。
用固定日期注入，模拟时间流逝验证到期复习。
"""
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from app.db import VocabDB
from app.core.study import StudyService
from app.core.scheduler import SessionType


def make_service(seed_date: date = date(2026, 8, 12)) -> StudyService:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    svc = StudyService(db, today_fn=lambda: seed_date)
    svc._tmp_path = tmp.name  # 供 tearDown 清理
    return svc


def seed_learned(db, n: int = 30, due: str = "2026-01-01") -> None:
    """给拼写训练测试造"已学过(到期)"词 —— 拼写只练出现过的词。"""
    did = db._deck_id("zhuanshengben")
    rows = db._query("SELECT w.id FROM words w WHERE w.deck_id=?"
                     + db._core_only_cond("w") + " LIMIT ?", (did, n))
    for (wid,) in rows:
        db.upsert_review_state(wid, 3, 5, 2.5, due, 0, 0, 0,
                               stability=5.0, difficulty=5.0, fsrs_state=2,
                               last_review=due, reps=3)


class TestStudySession(unittest.TestCase):
    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    # ---------- 拼写训练（不背单词式听写） ----------

    def test_spelling_session_hides_word(self):
        seed_learned(self.db)
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        self.assertEqual(s["session_type"], "spelling")
        self.assertGreater(s["card_count"], 0)
        for card in s["cards"]:
            self.assertEqual(card["word"], "")          # 单词隐藏
            self.assertTrue(card["meaning"])            # 有释义可看
            self.assertTrue(card.get("audio_url"))      # 有发音地址（不暴露单词文本）

    def test_spelling_answer_by_typing(self):
        seed_learned(self.db)
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        card = s["cards"][0]
        real = self.db.get_word_by_id(card["word_id"])["word"]
        # 拼对
        r = self.svc.answer(s["session_id"], card["word_id"], 3, 0, spelling=real)
        self.assertTrue(r["correct"])
        self.assertEqual(r["quality"], 5)
        self.assertEqual(r["word"], real)
        # 拼错（用另一张卡）
        card2 = s["cards"][1]
        r2 = self.svc.answer(s["session_id"], card2["word_id"], 3, 0, spelling="zzz")
        self.assertFalse(r2["correct"])
        self.assertEqual(r2["quality"], 1)


    def test_new_user_session_is_15_new_words(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(len(sess["cards"]), 25)   # 专升本固定 25 新词(2026-09 50:25)
        self.assertTrue(all(c["is_new"] for c in sess["cards"]))
        self.assertEqual(sess["plan"]["new_words"], 25)

    def test_new_session_all_core(self):
        """2026-09 拍板: 背单词只背核心层 —— 专升本新词应全部为 core(浏览页才全量)。"""
        from app.vocab_features import tier_of
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(len(sess["cards"]), 25)
        new_cards = [c for c in sess["cards"] if c["is_new"]]
        self.assertEqual(len(new_cards), 25)
        tiers = [tier_of(c["word"]) for c in new_cards]
        self.assertEqual(tiers.count("core"), 25, tiers)

    def test_split_targets_four_levels(self):
        """智能分层档位：起步 3:2:0 → 进阶 2:2:1 → 攻坚 1:3:1 → 冲刺 0:3:2。"""
        self.assertEqual(StudyService._split_targets(5, 0), (3, 2, 0))
        self.assertEqual(StudyService._split_targets(5, 1), (2, 2, 1))
        self.assertEqual(StudyService._split_targets(5, 2), (1, 3, 1))
        self.assertEqual(StudyService._split_targets(5, 3), (0, 3, 2))

    def test_mastery_level_progression(self):
        """进度/掌握率越高 → 难度档位越高；心流 BOOST+1、COOLDOWN-1。"""
        from app.core.scheduler import FlowState

        class FakeDB:
            def __init__(self, p):
                self.p = p
            def deck_progress(self, deck_id):
                learned = int(100 * self.p)
                return {"total": 100, "learned": learned,
                        "mastered": int(learned * 0.5)}
            def recent_days(self, n):
                return [{"correct": 8, "wrong": 2}] * n
            def close(self):
                pass

        svc = self.svc
        for p, expect in ((0.0, 0), (0.3, 1), (0.6, 2), (0.9, 3)):
            svc.db = FakeDB(p)
            self.assertEqual(svc._mastery_level(1, FlowState.NORMAL), expect,
                             f"progress={p}")
        svc.db = FakeDB(0.0)
        self.assertEqual(svc._mastery_level(1, FlowState.BOOST), 1)
        self.assertEqual(svc._mastery_level(1, FlowState.COOLDOWN), 0)

    def test_cards_carry_full_word_details(self):
        sess = self.svc.start_session("cet4", SessionType.NORMAL)
        card = sess["cards"][0]
        for field in ("word_id", "word", "phonetic", "meaning"):
            self.assertIn(field, card)
        self.assertTrue(card["word"].isalpha())

    def test_micro_session_3_cards(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.MICRO)
        self.assertEqual(len(sess["cards"]), 3)

    # ---------- 答题 ----------

    def test_answer_quality5_sets_fsrs_interval(self):
        # FSRS：满分=Easy → 直接排 8 天后复习，并写入稳定性/难度状态
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        card = sess["cards"][0]
        res = self.svc.answer(sess["session_id"], card["word_id"], quality=5, response_time_ms=800)
        self.assertTrue(res["correct"])
        self.assertEqual(res["streak"], 1)
        rs = self.db.get_review_state(card["word_id"])
        self.assertEqual(rs["interval_days"], 8)
        self.assertEqual(rs["n"], 1)
        self.assertEqual(rs["due_date"], "2026-08-20")
        self.assertGreater(rs["stability"], 0)
        self.assertGreater(rs["difficulty"], 0)

    def test_answer_wrong_resets_progress(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        card = sess["cards"][0]
        res = self.svc.answer(sess["session_id"], card["word_id"], quality=2, response_time_ms=900)
        self.assertFalse(res["correct"])
        rs = self.db.get_review_state(card["word_id"])
        self.assertEqual(rs["interval_days"], 1)   # 低分 → 明天就回来
        self.assertEqual(rs["consecutive_wrong"], 1)
        self.assertEqual(rs["n"], 1)               # 已算复习过一次

    def test_no_duplicate_cards_in_one_session(self):
        sess = self.svc.start_session("cet4", SessionType.NORMAL)
        ids = [c["word_id"] for c in sess["cards"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_session_done_after_all_cards(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        sid = sess["session_id"]
        done = False
        for card in sess["cards"]:
            res = self.svc.answer(sid, card["word_id"], quality=4, response_time_ms=500)
            done = res["session_done"]
        self.assertTrue(done)

    def test_answer_in_session_excluded_from_next(self):
        sess = self.svc.start_session("cet4", SessionType.NORMAL)
        sid = sess["session_id"]
        self.svc.answer(sid, sess["cards"][0]["word_id"], quality=5, response_time_ms=500)
        # 答完剩余卡
        for card in sess["cards"][1:]:
            self.svc.answer(sid, card["word_id"], quality=4, response_time_ms=500)
        # 新会话不应再出已答词（它们已有复习状态，不是"新词"）
        sess2 = self.svc.start_session("cet4", SessionType.NORMAL)
        new_ids = {c["word_id"] for c in sess2["cards"] if c["is_new"]}
        self.assertNotIn(sess["cards"][0]["word_id"], new_ids)

    # ---------- 心流调节（跨会话记忆） ----------

    def test_boost_after_3_consecutive_correct(self):
        sess1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess1["cards"]:
            self.svc.answer(sess1["session_id"], card["word_id"], quality=5, response_time_ms=400)
        sess2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(sess2["plan"]["new_words"], 27)  # 25+2 心流奖励
        self.assertFalse(sess2["plan"]["suggest_break"])

    def test_cooldown_after_2_consecutive_wrong(self):
        sess1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess1["cards"][:2]:
            self.svc.answer(sess1["session_id"], card["word_id"], quality=0, response_time_ms=600)
        sess2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(sess2["plan"]["new_words"], 2)  # 降量
        self.assertTrue(sess2["plan"]["suggest_break"])  # 提示休息

    def test_retry_wrong_twice_moves_on(self):
        """连错重学：答错→重学→再错 = 真遗忘，会话必须继续往下（不能死循环）。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][0]["word_id"]
        r1 = self.svc.answer(sess["session_id"], wid, 1)
        self.assertFalse(r1["correct"])
        self.assertEqual(r1["next_card"]["word_id"], wid)      # 第一次错 → 重学同一个词
        self.assertIn("examples", r1["next_card"])             # 重学卡已补全可直接渲染
        self.assertIn("phonemes", r1["next_card"])
        r2 = self.svc.answer(sess["session_id"], wid, 1)        # 重学再错
        self.assertFalse(r2["correct"])
        self.assertIsNotNone(r2["next_card"])                   # 不卡死，继续下一张
        self.assertNotEqual(r2["next_card"]["word_id"], wid)
        # 同一个词不能再答第三次
        with self.assertRaises(ValueError):
            self.svc.answer(sess["session_id"], wid, 1)

    def test_retry_stats_count_each_word_once(self):
        """重学不重复计数：一个词无论答几次，统计/每日数据只算一次。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        cards = sess["cards"]
        wid0 = cards[0]["word_id"]
        self.svc.answer(sess["session_id"], wid0, 1)   # 错
        self.svc.answer(sess["session_id"], wid0, 1)   # 重学再错（真遗忘）
        for c in cards[1:]:
            self.svc.answer(sess["session_id"], c["word_id"], 5)
        rows = self.db.session_answers_detail(sess["session_id"])
        self.assertEqual(len(rows), len(cards))        # 每词一条，没有重复行
        f = self.svc.finish_session(sess["session_id"])
        self.assertEqual(f["total"], len(cards))
        self.assertEqual(f["wrong"], 1)
        self.assertEqual(f["new_learned"], len(cards))
        d = self.db.get_daily_stats("2026-08-12")
        self.assertEqual(d["new_count"], len(cards))
        self.assertEqual(d["correct"] + d["wrong"], len(cards))

    def test_retry_correct_updates_final_outcome(self):
        """答错→重学答对：最终按答对计，且仍只有一条记录。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][0]["word_id"]
        self.svc.answer(sess["session_id"], wid, 1)   # 错 → requeue
        r = self.svc.answer(sess["session_id"], wid, 5)  # 重学答对
        self.assertTrue(r["correct"])
        rows = [a for a in self.db.session_answers_detail(sess["session_id"]) if a[1] == wid]
        self.assertEqual(len(rows), 1)
        self.assertGreaterEqual(rows[0][2], 3)        # 落库的是最终(对)的结果

    def test_resume_returns_all_cards_for_dictation(self):
        """续学返回全部原始卡（背诵默写用），不能只剩没背完的。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for c in sess["cards"][:2]:
            self.svc.answer(sess["session_id"], c["word_id"], 5)   # 学 2 张后退出
        r = self.svc.resume_session(sess["session_id"])
        self.assertLess(len(r["cards"]), len(sess["cards"]))              # 剩余 < 全部
        self.assertEqual(len(r["all_cards"]), len(sess["cards"]))         # 默写 = 全部
        self.assertEqual({c["word_id"] for c in r["all_cards"]},
                         {c["word_id"] for c in sess["cards"]})
        for c in r["all_cards"]:
            self.assertTrue(c["word"])                                    # 默写需要单词本体

    def test_finish_twice_does_not_double_stats(self):
        """重复提交 finish 不能把每日统计算两遍。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for c in sess["cards"]:
            self.svc.answer(sess["session_id"], c["word_id"], 5)
        self.svc.finish_session(sess["session_id"])
        d1 = self.db.get_daily_stats("2026-08-12")
        self.svc.finish_session(sess["session_id"])                       # 重复提交
        d2 = self.db.get_daily_stats("2026-08-12")
        self.assertEqual(d1["new_count"], d2["new_count"])
        self.assertEqual(d1["correct"], d2["correct"])
        self.assertEqual(d1["review_count"], d2["review_count"])

    def test_answer_after_finish_raises(self):
        """会话结束后不能再答题（防止脏数据写入）。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][0]["word_id"]
        self.svc.answer(sess["session_id"], wid, 5)
        self.svc.finish_session(sess["session_id"])
        with self.assertRaises(ValueError):
            self.svc.answer(sess["session_id"], wid, 5)

    def test_review_due_words_prioritized_next_session(self):
        # 学 5 个词并答 Good → FSRS 排 2 天后到期
        sess1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        learned = [c["word_id"] for c in sess1["cards"]]
        for card in sess1["cards"]:
            self.svc.answer(sess1["session_id"], card["word_id"], quality=4, response_time_ms=500)
        # 时间前进 2 天 → 5 个词全部到期
        self.svc.today_fn = lambda: date(2026, 8, 14)
        sess2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        due_ids = {c["word_id"] for c in sess2["cards"] if not c["is_new"]}
        self.assertEqual(due_ids, set(learned))
        self.assertGreaterEqual(sess2["plan"]["review_words"], 5)

    # ---------- 会话完成 + 统计 ----------

    def test_finish_updates_daily_stats(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for i, card in enumerate(sess["cards"]):
            q = 5 if i < 3 else 2
            self.svc.answer(sess["session_id"], card["word_id"], quality=q, response_time_ms=500)
        summary = self.svc.finish_session(sess["session_id"])
        self.assertEqual(summary["correct"], 3)
        self.assertEqual(summary["wrong"], 22)
        self.assertEqual(summary["accuracy"], 0.12)
        day = self.db.get_daily_stats("2026-08-12")
        self.assertIsNotNone(day)
        self.assertEqual(day["new_count"], 25)

    def test_streak_3_consecutive_days(self):
        for i in range(3):
            day = date(2026, 8, 10) + timedelta(days=i)
            self.db.upsert_daily_stats(day.isoformat(), new=3, review=1, correct=3, wrong=1, seconds=120)
        self.assertEqual(self.svc.calc_streak(), 3)

    def test_streak_breaks_on_gap(self):
        self.db.upsert_daily_stats("2026-08-10", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.db.upsert_daily_stats("2026-08-12", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.assertEqual(self.svc.calc_streak(), 1)  # 昨天(11日)断了，从今天(12日)算 1 天

    def test_overview_counts(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess["cards"]:
            self.svc.answer(sess["session_id"], card["word_id"], quality=5, response_time_ms=400)
        self.svc.finish_session(sess["session_id"])
        ov = self.svc.overview()
        self.assertEqual(ov["learned_words"], 25)
        self.assertGreater(ov["total_words"], 5000)
        self.assertIn("mastery_levels", ov)

    def test_review_topup_when_due_insufficient(self):
        """标准学习：到期不足时，从「未来 7 天内会到期」的已学词补足（2026-10 效率优化）。"""
        from datetime import date
        # 第 1 天学 25 词(Good → FSRS 排若干天后)
        s1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for c in s1["cards"]:
            self.svc.answer(s1["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s1["session_id"])
        # 第 2 天（时间正向推进一天）：到期 0，但从「7 天内会到期」的已学词补足
        self.svc.today_fn = lambda: date(2026, 8, 13)
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        review_cards = [c for c in s2["cards"] if not c["is_new"]]
        # 补足后应等于实际补到的数量（不再硬凑满 25）
        self.assertEqual(s2["plan"]["review_words"], len(review_cards))
        self.assertGreater(len(review_cards), 0, "7 天内到期的已学词应被补进复习")



    # ---------- ??????????? + ???? ----------

    def test_cards_carry_multi_examples(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess["cards"]:
            self.assertIsInstance(card.get("examples"), list)
            self.assertGreaterEqual(len(card["examples"]), 1, "????? 1 ???")
            self.assertTrue(card["examples"][0]["en"])
            # ?????????????
            self.assertEqual(card["examples"][0]["en"], card["example"])
            if len(card["examples"]) > 1:
                self.assertTrue(any(e["src"] for e in card["examples"]), "????????")

    def test_weak_session_reuses_given_words(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        ids = [c["word_id"] for c in sess["cards"]][:3]
        weak = self.svc.start_weak_session(ids)
        self.assertTrue(weak["weak_retry"])
        self.assertEqual(weak["card_count"], 3)
        self.assertEqual([c["word_id"] for c in weak["cards"]], ids)
        for card in weak["cards"]:
            self.assertGreaterEqual(len(card["examples"]), 1)

    def test_weak_session_empty_rejected(self):
        with self.assertRaises(ValueError):
            self.svc.start_weak_session([])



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
        seed_learned(self.db)
        d, c = self._first_word(SessionType.SPELLING)
        r = self.svc.answer(d["session_id"], c["word_id"], 3, 0, spelling="zzz")
        self.assertTrue(r["collected"])
        words, _ = self.db.collected_words(limit=200)
        w = c.get("word_secret") or c["word"]
        self.assertIn(w.lower(), [x["word"].lower() for x in words])

    def test_spelling_correct_not_collected(self):
        seed_learned(self.db)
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


if __name__ == "__main__":
    unittest.main()


class TestReviewCountAccumulates(unittest.TestCase):
    """复习后「今日复习数」必须增加（回归：bfcache 显示旧值是前端问题，后端必须正确累计）。"""

    def setUp(self):
        from datetime import date
        self.svc = make_service(date(2026, 8, 1))
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def test_review_increases_daily_review_count(self):
        from datetime import date, timedelta
        # 第 1 天学 5 个新词（Good → FSRS 排 2 天）
        s1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s1["plan"]["new_words"], 25)
        for c in s1["cards"]:
            self.svc.answer(s1["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s1["session_id"])
        d1 = self.db.get_daily_stats("2026-08-01")
        self.assertEqual(d1["new_count"], 25)
        self.assertEqual(d1["review_count"], 0)

        # 2 天后到期复习
        self.svc.today_fn = lambda: date(2026, 8, 3)
        due = self.db.due_count(self.db._deck_id("zhuanshengben"), "2026-08-03")
        self.assertEqual(due, 25)
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        review_cards = [c for c in s2["cards"] if not c["is_new"]]
        self.assertGreaterEqual(len(review_cards), 5)
        for c in s2["cards"]:
            self.svc.answer(s2["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s2["session_id"])
        d2 = self.db.get_daily_stats("2026-08-03")
        self.assertGreaterEqual(d2["review_count"], 5)
        # 复习数确实增加了（不是 0）
        self.assertGreater(d2["review_count"], 0)


class TestSpellingLenientJudge(unittest.TestCase):
    """拼写判定放宽：连字符/撇号不算错（e-mail=email、o'clock=oclock）。"""

    def setUp(self):
        from datetime import date
        self.svc = make_service(date(2026, 8, 15))
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def test_hyphen_and_apostrophe_accepted(self):
        seed_learned(self.db)
        sess = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        wid = sess["cards"][0]["word_id"]
        # 直接对任意词验证：去掉连字符/撇号后输入仍判对
        word = self.db.get_word_by_id(wid)["word"]
        no_sym = word.replace("-", "").replace("'", "")
        if no_sym != word:
            r = self.svc.answer(sess["session_id"], wid, 3, 0, spelling=no_sym)
            self.assertTrue(r["correct"], f"{word} 去掉符号应判对")
        else:
            r = self.svc.answer(sess["session_id"], wid, 3, 0, spelling=word.lower())
            self.assertTrue(r["correct"])

    def test_wrong_word_still_rejected(self):
        seed_learned(self.db)
        sess = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        wid = sess["cards"][0]["word_id"]
        word = self.db.get_word_by_id(wid)["word"]
        wrong = "zzzzz" if word != "zzzzz" else "yyyyy"
        r = self.svc.answer(sess["session_id"], wid, 3, 0, spelling=wrong)
        self.assertFalse(r["correct"])



class TestSpellingLearnedOnly(unittest.TestCase):
    """拼写训练只练"出现过的词"(2026-09 用户要求): 绝不引入新词。"""

    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.svc.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def _learned_ids(self):
        return {r[0] for r in self.db._query("SELECT word_id FROM review_state")}

    def test_spelling_zero_new_words_in_plan(self):
        seed_learned(self.db)
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        self.assertEqual(s["plan"]["new_words"], 0)
        self.assertGreater(s["card_count"], 0)

    def test_spelling_cards_all_learned(self):
        seed_learned(self.db, n=40)
        learned = self._learned_ids()
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        self.assertGreater(s["card_count"], 0)
        for c in s["cards"]:
            self.assertIn(c["word_id"], learned, "拼写卡出现了没学过的词")

    def test_spelling_fills_from_learned_when_not_due(self):
        # 已学但全部未到期(due 在未来): 仍应有卡(用已学词补足), 且不出现新词
        seed_learned(self.db, n=30, due="2099-01-01")
        learned = self._learned_ids()
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        self.assertGreater(s["card_count"], 0)
        for c in s["cards"]:
            self.assertIn(c["word_id"], learned)

    def test_spelling_no_new_when_nothing_learned(self):
        # 什么都没学过 → 拼写训练 0 卡(宁可空, 也不塞新词)
        s = self.svc.start_session("zhuanshengben", SessionType.SPELLING)
        self.assertEqual(s["card_count"], 0)
