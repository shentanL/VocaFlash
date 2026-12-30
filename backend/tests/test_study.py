# -*- coding: utf-8 -*-
"""学习会话引擎测试：会话编排、SM-2 落库、心流调节、打卡统计。
用固定日期注入，模拟时间流逝验证到期复习。
"""
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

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


    def test_new_user_session_is_30_new_words(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(len(sess["cards"]), 30)   # 专升本固定 30 新词 + 70 复习 = 一轮 100
        self.assertTrue(all(c["is_new"] for c in sess["cards"]))
        self.assertEqual(sess["plan"]["new_words"], 30)

    def test_new_session_all_core(self):
        """2026-09 拍板: 背单词只背核心层 —— 专升本新词应全部为 core(浏览页才全量)。"""
        from app.vocab_features import tier_of
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(len(sess["cards"]), 30)
        new_cards = [c for c in sess["cards"] if c["is_new"]]
        self.assertEqual(len(new_cards), 30)
        tiers = [tier_of(c["word"]) for c in new_cards]
        self.assertEqual(tiers.count("core"), 30, tiers)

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

    def test_new_quota_exhausted_no_boost(self):
        """心流加成不改数量；且当天新词额度用完 → 第二轮不再发新词（2026-11-25）。"""
        sess1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess1["cards"]:
            self.svc.answer(sess1["session_id"], card["word_id"], quality=5, response_time_ms=400)
        sess2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        # 今天已学满 30 个新词 → 第二轮新词配额 = 0，心流也不会加量
        self.assertEqual(sess2["plan"]["new_words"], 0)
        self.assertFalse(sess2["plan"]["suggest_break"])

    def test_cooldown_after_2_consecutive_wrong(self):
        sess1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess1["cards"][:2]:
            self.svc.answer(sess1["session_id"], card["word_id"], quality=0, response_time_ms=600)
        sess2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(sess2["plan"]["new_words"], 2)  # 降量
        self.assertTrue(sess2["plan"]["suggest_break"])  # 提示休息

    def test_retry_wrong_twice_moves_on(self):
        """答错不再立刻重复：隔 5 张主卡后重学；再错 = 真遗忘，继续往下。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][0]["word_id"]
        r = self.svc.answer(sess["session_id"], wid, 1)
        self.assertFalse(r["correct"])
        self.assertNotEqual(r["next_card"]["word_id"], wid,
                            "答错后下一张不能立刻又是同一个词")
        # 间隔 5 张主卡后，重学卡才插回来
        seen = 0
        while r["next_card"] and r["next_card"]["word_id"] != wid and seen < 8:
            nc = r["next_card"]
            r = self.svc.answer(sess["session_id"], nc["word_id"], 5)
            seen += 1
        self.assertEqual(r["next_card"]["word_id"], wid, "重学卡应在 5 张后回来")
        self.assertEqual(seen, 5)
        self.assertIn("examples", r["next_card"])             # 重学卡已补全可直接渲染
        self.assertIn("phonemes", r["next_card"])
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

    def test_seen_answer_cannot_be_rated_easy(self):
        """看了答案后再自评 5：最高按 Hard(2)/wrong，不进 long_term，也不能拿 Easy 间隔。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][0]["word_id"]
        r = self.svc.answer(sess["session_id"], wid, 5, 800,
                            first_try_correct=0, attempts=2, saw_answer=1)
        self.assertFalse(r["correct"])
        self.assertEqual(r["quality"], 2)
        self.assertTrue(self.db.card_in_retry(sess["session_id"], wid))
        q = self.db._query(
            "SELECT quality, saw_answer FROM session_answers WHERE session_id=? AND word_id=?",
            (sess["session_id"], wid))[0]
        self.assertEqual((q[0], q[1]), (2, 1))

    def test_first_try_wrong_cannot_be_rated_easy(self):
        """首错后自评最高 Good(3)，禁止用 Easy 拉长下次间隔。"""
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        wid = sess["cards"][1]["word_id"]
        r = self.svc.answer(sess["session_id"], wid, 5, 800,
                            first_try_correct=0, attempts=2, saw_answer=0)
        self.assertTrue(r["correct"])
        self.assertEqual(r["quality"], 3)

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
        # 专升本一轮 50 = 30 新 + 20 复习（新词优先占配额）→ 复习卡应是已学词的子集
        self.assertTrue(due_ids.issubset(set(learned)))
        self.assertGreaterEqual(len(due_ids), 20)
        self.assertGreaterEqual(sess2["plan"]["review_words"], 20)

    # ---------- 会话完成 + 统计 ----------

    def test_finish_updates_daily_stats(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for i, card in enumerate(sess["cards"]):
            q = 5 if i < 3 else 2
            self.svc.answer(sess["session_id"], card["word_id"], quality=q, response_time_ms=500)
        summary = self.svc.finish_session(sess["session_id"])
        self.assertEqual(summary["correct"], 3)
        self.assertEqual(summary["wrong"], 27)
        self.assertEqual(summary["accuracy"], 0.1)
        day = self.db.get_daily_stats("2026-08-12")
        self.assertIsNotNone(day)
        self.assertEqual(day["new_count"], 30)

    def test_streak_3_consecutive_days(self):
        for i in range(3):
            day = date(2026, 8, 10) + timedelta(days=i)
            self.db.upsert_daily_stats(day.isoformat(), new=3, review=1, correct=3, wrong=1, seconds=120)
        self.assertEqual(self.svc.calc_streak(), 3)

    def test_streak_breaks_on_gap(self):
        self.db.upsert_daily_stats("2026-08-10", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.db.upsert_daily_stats("2026-08-12", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.assertEqual(self.svc.calc_streak(), 1)  # 昨天(11日)断了，从今天(12日)算 1 天

    def test_streak_includes_weekly_assessment_day(self):
        # 11 号只提交了周测（没有 daily_stats），应把 10-11-12 连成 3 天
        self.db.upsert_daily_stats("2026-08-10", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.db.upsert_daily_stats("2026-08-12", new=3, review=0, correct=3, wrong=0, seconds=60)
        self.db._execute(
            "INSERT INTO weekly_assessments(user_key, week_start, week_end, status, submitted_at)"
            " VALUES('local', '2026-08-11', '2026-08-11', 'completed', '2026-08-11T09:00:00+08:00')")
        self.db._commit()
        self.assertEqual(self.svc.calc_streak(), 3)
        hist_dates = {d["date"] for d in self.db.all_daily_history()}
        self.assertIn("2026-08-11", hist_dates)

    def test_overview_counts(self):
        sess = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for card in sess["cards"]:
            self.svc.answer(sess["session_id"], card["word_id"], quality=5, response_time_ms=400)
        self.svc.finish_session(sess["session_id"])
        ov = self.svc.overview()
        self.assertEqual(ov["learned_words"], 30)
        self.assertGreater(ov["total_words"], 5000)
        self.assertIn("mastery_levels", ov)

    def test_review_topup_when_due_insufficient(self):
        """标准学习：到期不足时补足「未来 7 天内到期」的已学词，
        但**不补最近 3 天复习过的**（2026-11-24 修复「又是背过的」）。"""
        from datetime import date
        # 第 1 天学 25 词(Good → FSRS 排若干天后)
        s1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        day1_ids = {c["word_id"] for c in s1["cards"]}
        for c in s1["cards"]:
            self.svc.answer(s1["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s1["session_id"])
        # 第 2 天（时间正向推进一天）：昨天刚背过的不得再补进复习
        self.svc.today_fn = lambda: date(2026, 8, 13)
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        review_cards = [c for c in s2["cards"] if not c["is_new"]]
        self.assertFalse({c["word_id"] for c in review_cards} & day1_ids,
                         "最近 3 天复习过的词不得补进复习")
        self.assertEqual(s2["plan"]["review_words"], len(review_cards))

    def test_daily_new_quota_accumulates(self):
        """同一天开第二轮：新词配额要扣掉今天已学的，不能重置成 30。

        2026-11-25 用户投诉「吞新学词」——每轮都发 30 个新词，进度被重置。
        """
        s1 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        news = [c for c in s1["cards"] if c["is_new"]][:10]
        self.assertEqual(len(news), 10)
        for c in news:
            self.svc.answer(s1["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s1["session_id"])
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)  # 同一天
        self.assertLessEqual(s2["plan"]["new_words"], 20,
                             "今天已学 10 个新词，第二轮新词配额最多 20")
        self.assertGreaterEqual(s2["plan"]["new_words"], 0)

    def test_review_topup_uses_words_older_than_3_days(self):
        """补足仍然工作：5 天前复习过、未来到期的词会被补进复习。"""
        did = self.db._deck_id("zhuanshengben")
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?" + self.db._core_only_cond("w")
            + " LIMIT 12", (did,))
        ids = [r[0] for r in rows]
        self.assertEqual(len(ids), 12)
        for wid in ids:
            self.db.upsert_review_state(
                wid, 3, 5, 2.5, "2026-08-20", 0, 0, 0, stability=5.0, difficulty=5.0,
                fsrs_state=2, last_review="2026-08-05", reps=3, commit=False)
        self.db._commit()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        got = {c["word_id"] for c in s["cards"] if not c["is_new"]}
        self.assertTrue(got & set(ids), "5 天前复习过的词应可补足，实际补到 0 个")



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
        self.assertEqual(s1["plan"]["new_words"], 30)
        for c in s1["cards"]:
            self.svc.answer(s1["session_id"], c["word_id"], quality=4)
        self.svc.finish_session(s1["session_id"])
        d1 = self.db.get_daily_stats("2026-08-01")
        self.assertEqual(d1["new_count"], 30)
        self.assertEqual(d1["review_count"], 0)

        # 2 天后到期复习
        self.svc.today_fn = lambda: date(2026, 8, 3)
        due = self.db.due_count(self.db._deck_id("zhuanshengben"), "2026-08-03")
        self.assertEqual(due, 30)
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


class TestStaleResumeGuard(unittest.TestCase):
    """2026-11 修复：隔天旧会话不再续学 + 续学逐卡重校验 + is_new 实时判定。

    背景 BUG：点「上次还没学完」会拿到几天前的旧会话快照，里面的「新词」
    早已在别的会话学过，又被当新词重复背、重复计入当日统计。
    """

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

    def test_pending_ignores_session_started_yesterday(self):
        """隔天旧会话不进 pending —— 根治「继续上次拿到旧快照」。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        self.svc.answer(s["session_id"], first["word_id"], 5)
        self.assertIsNotNone(self.svc.pending_session("zhuanshengben"))
        self.svc.today_fn = lambda: date(2026, 8, 13)   # 过了一天
        self.assertIsNone(self.svc.pending_session("zhuanshengben"))

    def test_new_session_settles_yesterday_session(self):
        """隔天开新会话：旧会话自动收尾，已答题统计补写进旧日期。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for c in s["cards"][:3]:
            self.svc.answer(s["session_id"], c["word_id"], 5)
        self.svc.today_fn = lambda: date(2026, 8, 13)
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertGreater(s2["card_count"], 0)
        old = self.db.get_session(s["session_id"])
        self.assertTrue(old["ended_at"], "旧会话应被自动收尾")
        d = self.db.get_daily_stats("2026-08-12")
        self.assertEqual(d["new_count"], 3, "已答题应结算进 08-12")

    def test_resume_drops_cards_learned_elsewhere(self):
        """续学逐卡重校验：快照标新词的卡已在别处学过 → 丢弃并自动收尾。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        self.svc.answer(s["session_id"], first["word_id"], 5)   # 答 1 张后退出
        remaining_new = [c["word_id"] for c in s["cards"][1:] if c["is_new"]]
        self.assertTrue(remaining_new)
        # 模拟「这些词后来在别的会话学过了」
        for wid in remaining_new:
            self.db.upsert_review_state(wid, 1, 1, 2.5, "2026-08-20", 1, 0, 0,
                                        stability=3.0, difficulty=5.0, fsrs_state=2,
                                        last_review="2026-08-12", reps=1)
        with self.assertRaises(ValueError):
            self.svc.resume_session(s["session_id"])
        self.assertTrue(self.db.get_session(s["session_id"])["ended_at"],
                        "无剩余可学卡时会话应自动收尾")

    def test_resume_keeps_retry_cards(self):
        """重学队列的卡（答错排尾）即使今天已复习过也要保留。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        self.svc.answer(s["session_id"], first["word_id"], 1)   # 答错 → 重学队列
        r = self.svc.resume_session(s["session_id"])
        self.assertTrue(r["cards"])
        self.assertIn(first["word_id"], {c["word_id"] for c in r["cards"]},
                      "答错的词还在重学队列里，续学不能丢")

    def test_answer_is_new_uses_live_state(self):
        """旧快照 is_new=1 但词已学过：答题按复习计，不再重复计新词。"""
        did = self.db._deck_id("zhuanshengben")
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?"
            + self.db._core_only_cond("w") + " LIMIT 1", (did,))
        wid = rows[0][0]
        self.db.upsert_review_state(wid, 3, 5, 2.5, "2026-08-20", 1, 0, 0,
                                    stability=5.0, difficulty=5.0, fsrs_state=2,
                                    last_review="2026-08-11", reps=3)
        sid = self.db.create_session(did, "normal", 1, 0, "2026-08-12 09:00:00")
        self.db.add_session_cards(sid, [(wid, 1, 0)])   # 快照：标成新词
        self.svc.answer(sid, wid, 5)
        stats = self.db.session_answer_stats(sid)
        self.assertEqual(stats["new_answered"], 0, "已学过的词不能重复计为新词")
        self.assertEqual(stats["total"], 1)

    def test_abandon_closes_and_settles(self):
        """主动放弃：会话结束、已答题计入历史、pending 消失。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        first = s["cards"][0]
        self.svc.answer(s["session_id"], first["word_id"], 5)
        self.svc.abandon_session(s["session_id"])
        self.assertTrue(self.db.get_session(s["session_id"])["ended_at"])
        self.assertIsNone(self.svc.pending_session("zhuanshengben"))
        d = self.db.get_daily_stats("2026-08-12")
        self.assertEqual(d["new_count"], 1)
        with self.assertRaises(ValueError):
            self.svc.abandon_session(s["session_id"])   # 已结束，不可重复放弃

    def test_finish_settles_stats_by_answer_date(self):
        """跨午夜会话：答题统计按各自归属日落账（不再整段记到错误日期）。"""
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        for c in s["cards"][:2]:
            self.svc.answer(s["session_id"], c["word_id"], 5)
        self.svc.today_fn = lambda: date(2026, 8, 13)   # 跨天继续答
        for c in s["cards"][2:4]:
            self.svc.answer(s["session_id"], c["word_id"], 5)
        self.svc.finish_session(s["session_id"])
        d1 = self.db.get_daily_stats("2026-08-12")
        d2 = self.db.get_daily_stats("2026-08-13")
        self.assertEqual(d1["new_count"], 2)
        self.assertEqual(d2["new_count"], 2)


class TestQueueOrdering(unittest.TestCase):
    """2026-11 队列排序（研究依据版）：

    1) 可提取性 R 升序（最可能忘的先）
    2) 每日种子扰动（同天稳定、隔天变化）
    3) 形近/同义词至少隔 CLUSTER_GAP 张
    4) 前 2 张热身（前 8 里最短/最熟）
    5) 复习与新词交错（每 5 张复习插 1 张新词）
    """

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

    def _core_words(self, n: int) -> list[int]:
        did = self.db._deck_id("zhuanshengben")
        return [r[0] for r in self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?"
            + self.db._core_only_cond("w") + " ORDER BY w.id LIMIT ?", (did, n))]

    def _seed_due(self, ids, stability: float = 5.0,
                  last_review: str = "2026-08-01", due: str = "2026-08-12"):
        for wid in ids:
            self.db.upsert_review_state(wid, 3, 5, 2.5, due, 1, 0, 0,
                                        stability=stability, difficulty=5.0,
                                        fsrs_state=2, last_review=last_review, reps=3)

    def test_review_order_by_retrievability(self):
        """R 升序：越久没复习（越可能忘）的越先出现。"""
        ids = self._core_words(3)
        self._seed_due([ids[0]], last_review="2026-08-01")   # 11 天前 → R 最低
        self._seed_due([ids[1]], last_review="2026-08-10")   # 2 天前 → R 最高
        self._seed_due([ids[2]], last_review="2026-08-06")   # 6 天前 → 居中
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        review = [c["word_id"] for c in s["cards"] if not c["is_new"]]
        self.assertEqual(review[:3], [ids[0], ids[2], ids[1]])

    def test_review_block_then_new_block(self):
        """一轮模式：**分块不混搭** —— 先全部复习卡，再全部新词（2026-11 用户拍板）。"""
        self._seed_due(self._core_words(12))
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        flags = [c["is_new"] for c in s["cards"]]
        self.assertGreaterEqual(len(flags), 17)
        self.assertTrue(any(flags), "必须有新词卡")
        first_new = flags.index(True)
        self.assertGreater(first_new, 0, "新词块不能出现在最前面（复习优先）")
        self.assertTrue(all(flags[first_new:]),
                        "新词块之后不得再出现复习卡，实际: %s" % flags)

    def test_semantic_cluster_spaced(self):
        """形近/同义词在队列里至少隔 CLUSTER_GAP 张。"""
        from collections import defaultdict
        from app.core.study import _clusters_of
        self._seed_due(self._core_words(40))
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        words = {c["word_id"]: c["word"] for c in s["cards"]}
        order = [c["word_id"] for c in s["cards"] if not c["is_new"]]
        # 在本次真实队列里找「成员数恰为 2」的同簇词对（典型形近/同义词）
        members = defaultdict(list)
        for wid in order:
            for cid in _clusters_of(words.get(wid, "")):
                members[cid].append(wid)
        pair = next((tuple(mem) for mem in members.values() if len(mem) == 2), None)
        if not pair:
            self.skipTest("队列里没有成对同簇词")
        i, j = order.index(pair[0]), order.index(pair[1])
        self.assertGreaterEqual(abs(i - j), self.svc.CLUSTER_GAP)

    def test_daily_jitter_stable_same_day(self):
        """每日扰动：同一天内顺序稳定（刷新不重排），隔天变化。"""
        words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
        cards = [{"id": 900000 + i, "word": w, "_prio": 0.5} for i, w in enumerate(words)]

        def run(day):
            return [c["id"] for c in
                    self.svc._order_review_cards([dict(c) for c in cards], day)]

        self.assertEqual(run("2026-08-12"), run("2026-08-12"), "同一天内顺序必须稳定")
        self.assertNotEqual(run("2026-08-12"), run("2026-08-13"), "隔天顺序应变化")

    def test_warmup_never_displaces_urgent(self):
        """V2.1：队首含高危词（R<0.5）时不做热身，不得把高危词挤后。"""
        words = ["internationalization", "counterrevolutionary", "cat", "dog",
                 "elephant", "computer", "book", "tree", "sun", "moon"]
        cards = [{"id": 910000 + i, "word": w,
                  "_prio": 0.1 if i < 4 else 0.5} for i, w in enumerate(words)]
        out = self.svc._order_review_cards([dict(c) for c in cards], "2026-08-12")
        head = [c["word"] for c in out[:2]]
        # 队首只能是高危组（前 4 个）内部，不得插入热身短词
        self.assertTrue(set(head) <= {"internationalization", "counterrevolutionary",
                                      "cat", "dog"},
                        "队首必须是高危词，实际: %s" % head)

    def test_warmup_picks_short_words_when_safe(self):
        """V2.1：没有高危词时，热身取前 8 里最短的 2 张。"""
        words = ["elephant", "computer", "cat", "dog", "book", "tree", "sun", "moon"]
        cards = [{"id": 920000 + i, "word": w, "_prio": 0.9} for i, w in enumerate(words)]
        out = self.svc._order_review_cards([dict(c) for c in cards], "2026-08-12")
        head = {c["word"] for c in out[:2]}
        self.assertTrue(head <= {"cat", "dog", "sun", "moon", "book", "tree"},
                        "安全档下热身应是短词，实际: %s" % head)
        self.assertEqual(len(head), 2)

class TestSameDayNoRepeat(unittest.TestCase):
    """2026-11-24 用户投诉「中考复习又是今天背过的」回归测试。

    到期池枯竭时（中考大量词已 mastered），补足会从「未来到期」里拉，
    结果把当天刚背过的词再发一遍。修复：补足路径 skip_reviewed_days=3。
    """

    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def _seed(self, today_n: int, old_n: int):
        """造 today_n 个「今天复习过」+ old_n 个「5 天前复习过」的词，到期日都在未来。"""
        did = self.db._deck_id("zhuanshengben")
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?" + self.db._core_only_cond("w")
            + " LIMIT ?", (did, today_n + old_n))
        self.assertEqual(len(rows), today_n + old_n)
        today_ids, old_ids = [], []
        for i, (wid,) in enumerate(rows):
            lr = "2026-08-12" if i < today_n else "2026-08-07"
            (today_ids if i < today_n else old_ids).append(wid)
            self.db.upsert_review_state(
                wid, 3, 5, 2.5, "2026-08-25", 0, 0, 0, stability=5.0, difficulty=5.0,
                fsrs_state=2, last_review=lr, reps=3, commit=False)
        self.db._commit()
        return did, today_ids, old_ids

    def test_learned_words_skip_flag(self):
        did, today_ids, old_ids = self._seed(3, 3)
        plain = {w["id"] for w in self.db.learned_words(did, 10, today="2026-08-12")}
        skip = {w["id"] for w in self.db.learned_words(
            did, 10, today="2026-08-12", skip_reviewed_days=1)}
        self.assertTrue(plain & set(today_ids), "不传 flag 时应包含今天复习过的词")
        self.assertFalse(skip & set(today_ids), "skip_reviewed_days 必须排除今天复习过的词")
        self.assertTrue(skip & set(old_ids), "更早复习过的词仍应可用")

    def test_session_does_not_repeat_same_day(self):
        did, today_ids, _ = self._seed(3, 3)
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        got = {c["word_id"] for c in s["cards"]}
        self.assertFalse(got & set(today_ids),
                         "新一轮不得包含今天已经复习过的词: %s" % (got & set(today_ids)))


class TestRoundTwoSpellGate(unittest.TestCase):
    """二轮复习 + 拼写门禁（2026-11 用户设定 v2）。

    - 一轮：新词不锁，复习卡锁（先拼后翻）
    - 二轮（core 池全部学过）：新词归零；约 25% 薄弱词主动提取（锁拼写），其余识别复习
    - 拼错 → 服务端强制 quality=1 + 本轮重学；拼对 → 保留自评
    """

    def setUp(self):
        self.svc = make_service()
        self.db = self.svc.db
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.svc._tmp_path).unlink()
        except OSError:
            pass

    def _seed_full_pool(self) -> int:
        """给 core 池全部词造复习记录 → 词库进入二轮。"""
        did = self.db._deck_id("zhuanshengben")
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?" + self.db._core_only_cond("w"),
            (did,))
        due = "2026-01-01"
        for (wid,) in rows:
            self.db.upsert_review_state(
                wid, 3, 5, 2.5, due, 0, 0, 0, stability=5.0, difficulty=5.0,
                fsrs_state=2, last_review=due, reps=3, commit=False)
        self.db._commit()
        return len(rows)

    def test_gate_typo_selfrating_not_again(self):
        """拼错两次后按词义自评：最高 Good(3)，不强制 Again，spelling 单独记错。"""
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        c = s["cards"][0]
        r = self.svc.answer(s["session_id"], c["word_id"], 5, 900, spelling="zzz",
                            first_try_correct=0, attempts=3, saw_answer=0)
        self.assertTrue(r["correct"])
        self.assertEqual(r["quality"], 3)
        self.assertFalse(r["spell_ok"])
        self.assertFalse(self.db.card_in_retry(s["session_id"], c["word_id"]))

    def test_round_two_plan_and_gate(self):
        n = self._seed_full_pool()
        self.assertGreater(n, 0)
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["new_words"], 0)
        self.assertFalse(any(c["is_new"] for c in s["cards"]))
        self.assertTrue(s["cards"])
        modes = {c.get("review_modality") for c in s["cards"]}
        self.assertEqual(modes, {"active_recall", "recognition"},
                         "二轮应混合主动提取与识别，不再全轮强制拼写")
        self.assertEqual(s["plan"]["active_recall"],
                         sum(1 for c in s["cards"] if c["spell_required"]))
        for c in s["cards"]:
            if c["spell_required"]:
                self.assertEqual(c["review_modality"], "active_recall")
                self.assertEqual(c["word"], "", "门禁卡正面不能下发单词")
                self.assertTrue(c.get("word_secret"), "门禁卡需要前端即时判定用 word_secret")
                self.assertTrue(c.get("audio_url"))
            else:
                self.assertEqual(c["review_modality"], "recognition")
                self.assertTrue(c["word"], "识别卡正面应显示单词")
                self.assertFalse(c.get("word_secret"))

    def test_flag_spelling_decoupled_off_restores_strict_gate(self):
        """F5 回滚开关：解耦关闭时拼写错仍强制 Again。"""
        self._seed_full_pool()
        with patch.dict(os.environ, {"VOCAFLASH_REVIEW_SPELLING_DECOUPLED": "0"}):
            s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
            c = s["cards"][0]
            r = self.svc.answer(s["session_id"], c["word_id"], 5, 0, spelling="zzz")
            self.assertFalse(r["correct"])
            self.assertEqual(r["quality"], 1)
            self.assertFalse(r["spell_ok"])
            self.assertTrue(self.db.card_in_retry(s["session_id"], c["word_id"]))

    def test_flag_round_two_modalities_off_all_gate(self):
        """F5 回滚开关：题型自适应关闭时回到全门禁。"""
        self._seed_full_pool()
        with patch.dict(os.environ, {"VOCAFLASH_ROUND_TWO_MODALITIES": "0"}):
            s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
            self.assertTrue(s["cards"])
            self.assertTrue(all(c["spell_required"] for c in s["cards"]))
            self.assertTrue(all(c["review_modality"] == "active_recall" for c in s["cards"]))

    def test_flag_round_two_float_off_pads_to_quota(self):
        """F5 回滚开关：float 关闭时恢复用已学未到期词凑满配额。"""
        self._seed_full_pool()
        did = self.db._deck_id("zhuanshengben")
        self.db._execute(
            "UPDATE review_state SET due_date='2099-01-01' WHERE word_id IN"
            " (SELECT id FROM words WHERE deck_id=?)", (did,))
        ids = [r[0] for r in self.db._query(
            "SELECT r.word_id FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE w.deck_id=? LIMIT 2", (did,))]
        self.db._execute("UPDATE review_state SET due_date='2026-01-01' WHERE word_id IN (?,?)",
                         tuple(ids))
        self.db._commit()
        with patch.dict(os.environ, {"VOCAFLASH_ROUND_TWO_FLOAT": "0"}):
            s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
            self.assertEqual(s["plan"]["review_words"], 50)
            self.assertGreaterEqual(len(s["cards"]), 50)

    def test_round_two_weak_only_no_weak_no_gate(self):
        """F4：没有弱信号时（D1 不考拼写产出）不强制 25% 拼写门禁。"""
        self._seed_full_pool()
        did = self.db._deck_id("zhuanshengben")
        self.db._execute(
            "UPDATE review_state SET due_date='2026-08-12', last_review='2026-08-12',"
            " stability=100, difficulty=5, lapses=0, consecutive_wrong=0,"
            " mastery_state='learning' WHERE word_id IN"
            " (SELECT id FROM words WHERE deck_id=?)", (did,))
        self.db._commit()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"].get("active_recall", 0), 0)
        self.assertFalse(any(c["spell_required"] for c in s["cards"]))

    def test_round_two_next_card_keeps_modality(self):
        """服务端返回下一张卡时也要保留 recognition/active_recall，不能全变门禁。"""
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        by_id = {c["word_id"]: c for c in s["cards"]}
        c = next(c for c in s["cards"] if not c["spell_required"])
        r = self.svc.answer(s["session_id"], c["word_id"], 5, 700)
        nc = r["next_card"]
        self.assertIsNotNone(nc)
        self.assertIn(nc["word_id"], by_id)
        self.assertEqual(nc["spell_required"], by_id[nc["word_id"]]["spell_required"])
        self.assertEqual(nc["review_modality"], by_id[nc["word_id"]]["review_modality"])

    def test_round_two_floats_without_non_due_padding(self):
        """二轮到期不足时提前结束，不再拿未到期词硬凑满 50 张。"""
        self._seed_full_pool()
        did = self.db._deck_id("zhuanshengben")
        today = "2026-08-12"
        self.db._execute(
            "UPDATE review_state SET due_date='2099-01-01', last_review=? WHERE word_id IN"
            " (SELECT id FROM words WHERE deck_id=?)", (today, did))
        ids = [r[0] for r in self.db._query(
            "SELECT r.word_id FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE w.deck_id=? LIMIT 2", (did,))]
        self.db._execute("UPDATE review_state SET due_date='2026-01-01' WHERE word_id IN (?,?)",
                         tuple(ids))
        self.db._commit()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["review_words"], 2)
        self.assertEqual(s["plan"]["total_cards"], 2)
        self.assertEqual(len(s["cards"]), 2)
        reasons = self.db._query(
            "SELECT reason FROM session_cards WHERE session_id=?", (s["session_id"],))
        self.assertFalse(any("EXTRA_PRACTICE_FILL" in (r[0] or "") for r in reasons))

    def test_round_two_quota_matches_deck(self):
        """二轮复习量按词库区分：专升本 50 张、中考 _nd+_rd=100 —— 与首页 totalTarget 一致。

        回归自 2026-11-24：二轮分支曾无条件 `_nd + _rd`，把专升本 50 覆盖成 100，
        导致首页显示 50、学习页显示 1/100 的口径分裂。
        """
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["review_words"], 50)
        self.assertEqual(s["plan"]["total_cards"], 50)
        self.assertEqual(len(s["cards"]), 50)

    def test_round_two_zhongkao_keeps_hundred(self):
        """中考池学完 → 二轮仍是 100 张（30 新 + 70 复习全部并入复习）。"""
        did = self.db._deck_id("zhongkao")
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?" + self.db._learn_cond(did, "w"),
            (did,))
        self.assertGreater(len(rows), 0)
        due = "2026-01-01"
        for (wid,) in rows:
            self.db.upsert_review_state(
                wid, 3, 5, 2.5, due, 0, 0, 0, stability=5.0, difficulty=5.0,
                fsrs_state=2, last_review=due, reps=3, commit=False)
        self.db._commit()
        s = self.svc.start_session("zhongkao", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["total_cards"], 100)

    def _seed_full_pool_deck(self, deck_key: str, due: str = "2026-01-01",
                             last_review: str = "") -> int:
        """给指定词库的背单词池全部造复习记录 → 该池进入二轮。"""
        did = self.db._deck_id(deck_key)
        rows = self.db._query(
            "SELECT w.id FROM words w WHERE w.deck_id=?"
            + self.db._learn_cond(did, "w"), (did,))
        lr = last_review or due
        for (wid,) in rows:
            self.db.upsert_review_state(
                wid, 3, 5, 2.5, due, 0, 0, 0, stability=5.0, difficulty=5.0,
                fsrs_state=2, last_review=lr, reps=3, commit=False)
        self.db._commit()
        return len(rows)

    def _mark_due(self, deck_key: str, n: int) -> list[int]:
        did = self.db._deck_id(deck_key)
        ids = [r[0] for r in self.db._query(
            "SELECT w.id FROM words w JOIN review_state r ON r.word_id=w.id"
            " WHERE w.deck_id=? AND COALESCE(r.mastered,0)=0"
            " AND (r.reps>0 OR r.n>0 OR r.interval_days>0) LIMIT ?", (did, n))]
        for wid in ids:
            self.db._execute("UPDATE review_state SET due_date='2026-01-01',"
                             " last_review='2026-08-01' WHERE word_id=?", (wid,))
        self.db._commit()
        return ids

    def test_merged_round_two_combines_both_pools_and_sources(self):
        """中考池 + 专升本核心池都二轮 → 标准学习一轮合并两池到期卡。"""
        self._seed_full_pool_deck("zhongkao", due="2099-01-01", last_review="2026-08-12")
        self._seed_full_pool_deck("zhuanshengben", due="2099-01-01", last_review="2026-08-12")
        zk_due = self._mark_due("zhongkao", 2)
        zsb_due = self._mark_due("zhuanshengben", 3)
        s = self.svc.start_session("zhongkao", SessionType.NORMAL)
        self.assertTrue(s["plan"].get("merged_round2"))
        self.assertEqual(s["plan"]["round"], 2)
        self.assertEqual(s["plan"]["new_words"], 0)
        self.assertEqual(s["plan"]["merge_decks"], ["zhongkao", "zhuanshengben"])
        got = {c["word_id"] for c in s["cards"]}
        self.assertTrue(set(zk_due).issubset(got))
        self.assertTrue(set(zsb_due).issubset(got))
        self.assertEqual(len(got), 5)
        self.assertEqual(s["plan"]["review_words"], 5)
        self.assertEqual(s["plan"]["total_cards"], 5)
        self.assertEqual({c.get("deck_key") for c in s["cards"]},
                         {"zhongkao", "zhuanshengben"})
        self.assertTrue(self.db.session_is_merged_round2(s["session_id"]))
        # 从另一入口开标准学习也必须得到同一份合并（并收尾上一份）
        s2 = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertTrue(s2["plan"].get("merged_round2"))
        self.assertEqual({c["word_id"] for c in s2["cards"]}, got)

    def test_merged_preview_matches_start_without_creating_session(self):
        """首页/21天预览：与真实开局同一套取卡逻辑，但只读不建会话。"""
        self._seed_full_pool_deck("zhongkao", due="2099-01-01", last_review="2026-08-12")
        self._seed_full_pool_deck("zhuanshengben", due="2099-01-01", last_review="2026-08-12")
        self._mark_due("zhongkao", 2)
        self._mark_due("zhuanshengben", 3)
        prev = self.svc.preview_standard_session("zhuanshengben")
        self.assertIsNotNone(prev)
        prev = prev or {}
        self.assertEqual(prev["card_count"], 5)
        before = self.db._query("SELECT COUNT(*) FROM study_sessions")[0][0]
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        after = self.db._query("SELECT COUNT(*) FROM study_sessions")[0][0]
        self.assertEqual(after, before + 1)
        self.assertEqual(prev["card_count"], len(s["cards"]))
        self.assertEqual(prev["new_count"], sum(1 for c in s["cards"] if c.get("is_new")))
        self.assertEqual(prev["review_count"], prev["card_count"] - prev["new_count"])

    def test_merged_round_two_pending_and_resume_visible_from_both_decks(self):
        self._seed_full_pool_deck("zhongkao", due="2099-01-01", last_review="2026-08-12")
        self._seed_full_pool_deck("zhuanshengben", due="2099-01-01", last_review="2026-08-12")
        self._mark_due("zhongkao", 1)
        self._mark_due("zhuanshengben", 1)
        s = self.svc.start_session("zhongkao", SessionType.NORMAL)
        self.assertEqual(len(s["cards"]), 2)
        self.svc.answer(s["session_id"], s["cards"][0]["word_id"], 4)
        p1 = self.svc.pending_session("zhongkao")
        p2 = self.svc.pending_session("zhuanshengben")
        self.assertIsNotNone(p1)
        self.assertIsNotNone(p2)
        self.assertEqual(p1["session_id"], p2["session_id"])
        self.assertEqual(p1["label"], "二轮合并复习")
        r = self.svc.resume_session(s["session_id"])
        self.assertTrue(r["plan"].get("merged_round2"))
        self.assertTrue(r.get("merged_round2"))
        self.assertEqual(len(r["cards"]), 1)

    def test_merge_flag_off_keeps_single_deck_round_two(self):
        """回滚开关关闭时，标准学习仍按当前所选词库单独二轮。"""
        self._seed_full_pool_deck("zhongkao", due="2099-01-01", last_review="2026-08-12")
        self._seed_full_pool_deck("zhuanshengben", due="2099-01-01", last_review="2026-08-12")
        zk_due = self._mark_due("zhongkao", 1)
        self._mark_due("zhuanshengben", 1)
        with patch.dict(os.environ, {"VOCAFLASH_ROUND_TWO_MERGE": "0"}):
            s = self.svc.start_session("zhongkao", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 2)
        self.assertFalse(s["plan"].get("merged_round2"))
        self.assertEqual({c["word_id"] for c in s["cards"]}, set(zk_due))

    def test_round_one_new_cards_not_gated(self):
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        self.assertEqual(s["plan"]["round"], 1)
        news = [c for c in s["cards"] if c["is_new"]]
        self.assertTrue(news, "新用户第一轮必须有新词")
        for c in news:
            self.assertFalse(c["spell_required"])
            self.assertTrue(c["word"])

    def test_single_letter_word_never_gets_spell_gate(self):
        """a / I 这类单字母词不给拼写门禁：半盲提示已给完整个词，没有空位可填。"""
        c = {"id": 1, "word": "a", "phonetic": "ə; eɪ", "meaning": "art. 一（个）；每一（个）",
             "example": "Would you like a sandwich?", "example_cn": "来块三明治好吗？"}
        item = self.svc._card_item(c, False, set(), spell_gate=True)
        self.assertFalse(item["spell_required"])
        self.assertEqual(item["word"], "a")
        c2 = {"id": 2, "word": "am", "phonetic": "æm", "meaning": "v. 是",
              "example": "I am fine.", "example_cn": "我很好。"}
        item2 = self.svc._card_item(c2, False, set(), spell_gate=True)
        self.assertTrue(item2["spell_required"])

    def test_spell_wrong_does_not_override_meaning_rating(self):
        """W1：普通复习拼错只记 spelling 维度，不再把词义自评强制成 Again。"""
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        c = s["cards"][0]
        r = self.svc.answer(s["session_id"], c["word_id"], 5, 0, spelling="zzz")
        self.assertTrue(r["correct"])
        self.assertEqual(r["quality"], 5)
        self.assertFalse(r["spell_ok"])
        self.assertFalse(self.db.card_in_retry(s["session_id"], c["word_id"]))

    def test_spell_correct_keeps_self_rating(self):
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        c = s["cards"][0]
        real = self.db.get_word_by_id(c["word_id"])["word"]
        # 严格判定（2026-11 用户拍板）：完全一致才判对，拼对保留用户自评
        r = self.svc.answer(s["session_id"], c["word_id"], 3, 0, spelling=real)
        self.assertTrue(r["spell_ok"])
        self.assertEqual(r["quality"], 3)
        self.assertTrue(r["correct"])

    def test_spell_case_mismatch_is_recorded_separately(self):
        """拼写严格判定保留在 spell_ok/spelling 维度，但不绑架词义评分。"""
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.NORMAL)
        c = s["cards"][1]
        real = self.db.get_word_by_id(c["word_id"])["word"]
        r = self.svc.answer(s["session_id"], c["word_id"], 3, 0, spelling=real.upper() + "-")
        self.assertFalse(r["spell_ok"])
        self.assertEqual(r["quality"], 3)
        self.assertTrue(r["correct"])

    def test_micro_round_two_no_new(self):
        self._seed_full_pool()
        s = self.svc.start_session("zhuanshengben", SessionType.MICRO)
        self.assertEqual(s["plan"]["new_words"], 0)
        self.assertLessEqual(s["card_count"], 3)

    def test_bedtime_not_gated(self):
        """睡前/晨读是快速回忆流程，不锁拼写。"""
        self._seed_full_pool()
        try:
            s = self.svc.start_bedtime_session("zhuanshengben")
        except ValueError:
            self.skipTest("今天没有顽固词")
        for c in s["cards"]:
            self.assertFalse(c["spell_required"])
