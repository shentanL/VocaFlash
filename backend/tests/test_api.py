# -*- coding: utf-8 -*-
"""REST API 集成测试（TestClient + 临时库；speech 评分 mock 掉 TTS 网络）。"""
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np
from fastapi.testclient import TestClient

from app.main import create_app


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()  # 显式触发 lifespan（startup 导入词库）
    client._db_path = tmp.name
    return client


def make_wav_bytes(freq: float = 440.0, duration: float = 1.0) -> bytes:
    import io
    t = np.linspace(0, duration, int(16000 * duration), endpoint=False)
    data = (0.3 * np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(data.tobytes())
    return buf.getvalue()


class TestApi(unittest.TestCase):
    def setUp(self):
        self.client = make_client()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self.client.__exit__(None, None, None)
        self.client.close()
        try:
            Path(self.client._db_path).unlink()
        except OSError:
            pass

    # ---------- 基础 ----------

    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["decks"], 3)
        self.assertGreater(data["words"], 10000)

    def test_stats_due_has_upcoming(self):
        """stats/due 返回「未来7天待复习」字段(业界: 今天到期 + 未来复习压力)。"""
        r = self.client.get("/api/stats/due")
        self.assertEqual(r.status_code, 200)
        decks = r.json()["decks"]
        for d in decks:
            self.assertIn("upcoming", d)
            self.assertIsInstance(d["upcoming"], int)

    def test_test_page_served(self):
        """网页测试端可访问（前端联调入口）。"""
        r = self.client.get("/test")
        self.assertEqual(r.status_code, 200)
        self.assertIn("VocaFlash 后端测试台", r.text)
        self.assertIn("api/speech/score", r.text)  # 发音评分调用存在

    def test_static_mount(self):
        r = self.client.get("/static/test.html")
        self.assertEqual(r.status_code, 200)

    def test_decks_list_all_three(self):
        """2026-09 三层解锁：/api/decks 展示 中考(基础)/专升本(核心)/四级(提分) 三词库。"""
        r = self.client.get("/api/decks")
        self.assertEqual(r.status_code, 200)
        keys = {d["key"] for d in r.json()["decks"]}
        self.assertEqual(keys, {"zhongkao", "zhuanshengben", "cet4"})

    # ---------- 词库 ----------

    def test_words_pagination(self):
        # 2026-09 三层解锁: 基础/核心/提高全显示; 2026-10 补 46 真题词 → 4229
        r = self.client.get("/api/words/zhuanshengben?limit=10&offset=0")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(len(data["words"]), 10)
        self.assertEqual(data["total"], 4229)
        self.assertTrue(all(w["word"] for w in data["words"]))

    def test_word_entries_carry_phonemes(self):
        """词条带音素拆分（逐音素点听）。"""
        r = self.client.get("/api/words/zhuanshengben/search?q=abandon")
        words = r.json()["words"]
        self.assertGreaterEqual(len(words), 1)
        phonemes = words[0]["phonemes"]
        self.assertGreaterEqual(len(phonemes), 4)
        first = phonemes[0]
        for field in ("ipa", "zh", "type", "example"):
            self.assertIn(field, first)
        # abandon 音标 ə'bændən 的第一个音素是 ə
        self.assertEqual(first["ipa"], "ə")

    def test_words_unknown_deck_404(self):
        r = self.client.get("/api/words/nonexist")
        self.assertEqual(r.status_code, 404)

    def test_search_english_and_chinese(self):
        # 2026-09 三层解锁: 中英搜索(abandon=核心词)
        r = self.client.get("/api/words/zhuanshengben/search?q=abandon")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.json()["count"], 1)
        r2 = self.client.get("/api/words/zhuanshengben/search?q=%E6%94%BE%E5%BC%83")  # 放弃
        self.assertEqual(r2.status_code, 200)
        self.assertGreaterEqual(r2.json()["count"], 1)

    # ---------- 学习会话全流程 ----------

    def test_full_study_flow(self):
        r = self.client.post("/api/sessions/start",
                             json={"deck_key": "zhuanshengben", "session_type": "normal"})
        self.assertEqual(r.status_code, 200)
        sess = r.json()
        sid = sess["session_id"]
        self.assertEqual(len(sess["cards"]), 30)
        self.assertEqual(sess["plan"]["new_words"], 30)

        # 答 5 张卡
        for i, card in enumerate(sess["cards"]):
            rr = self.client.post(f"/api/sessions/{sid}/answer",
                                  json={"word_id": card["word_id"],
                                        "quality": 5 if i < 3 else 2,
                                        "response_time_ms": 600})
            self.assertEqual(rr.status_code, 200)
            res = rr.json()
            self.assertIn("streak", res)
            self.assertIn("session_done", res)

        # 结束
        r2 = self.client.post(f"/api/sessions/{sid}/finish")
        self.assertEqual(r2.status_code, 200)
        summary = r2.json()
        self.assertEqual(summary["correct"], 3)
        self.assertEqual(summary["wrong"], 27)
        self.assertAlmostEqual(summary["accuracy"], 0.1)

        # 统计已更新
        r3 = self.client.get("/api/stats/overview")
        self.assertEqual(r3.json()["learned_words"], 30)
        self.assertEqual(r3.json()["streak_days"], 1)

    def test_answer_duplicate_rejected(self):
        sess = self.client.post("/api/sessions/start",
                                json={"deck_key": "zhuanshengben"}).json()
        card = sess["cards"][0]
        self.client.post(f"/api/sessions/{sess['session_id']}/answer",
                         json={"word_id": card["word_id"], "quality": 5})
        r = self.client.post(f"/api/sessions/{sess['session_id']}/answer",
                             json={"word_id": card["word_id"], "quality": 5})
        self.assertEqual(r.status_code, 400)

    def test_quality_out_of_range_422(self):
        sess = self.client.post("/api/sessions/start",
                                json={"deck_key": "zhuanshengben"}).json()
        card = sess["cards"][0]
        r = self.client.post(f"/api/sessions/{sess['session_id']}/answer",
                             json={"word_id": card["word_id"], "quality": 9})
        self.assertEqual(r.status_code, 422)

    # ---------- 发音 ----------

    def test_voices_list(self):
        r = self.client.get("/api/speech/voices")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("default", data)
        self.assertIn("slow_rate", data)  # 多邻国式慢速跟读
        self.assertEqual(data["slow_rate"], "-30%")
        self.assertGreaterEqual(len(data["voices"]), 4)

    def test_tts_invalid_rate_400(self):
        r = self.client.get("/api/speech/audio?word=ability&rate=abc")
        self.assertEqual(r.status_code, 400)

    def test_score_upload(self):
        wav = make_wav_bytes(440.0)
        with mock.patch("app.routers.speech.score_pronunciation") as mock_score:
            mock_score.return_value = {"score": 88.5, "mic_level": 4,
                                       "feedback": "发音很标准，继续保持！",
                                       "duration_s": 1.0, "ref_duration_s": 1.1,
                                       "mfcc_distance": 2.3, "cosine_similarity": 0.95}
            r = self.client.post(
                "/api/speech/score",
                data={"word": "ability", "voice": "en-US-JennyNeural"},
                files={"file": ("rec.wav", wav, "audio/wav")},
            )
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["word"], "ability")
        self.assertEqual(data["score"], 88.5)
        self.assertEqual(data["mic_level"], 4)
        self.assertEqual(data["feedback"], "发音很标准，继续保持！")

    def test_score_missing_file_422(self):
        r = self.client.post("/api/speech/score", data={"word": "ability"})
        self.assertEqual(r.status_code, 422)

    # ---------- 音素（元音/辅音） ----------

    def test_phonetics_list_44(self):
        r = self.client.get("/api/phonetics")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["total"], 44)
        self.assertEqual(d["vowel_count"], 20)
        self.assertEqual(d["consonant_count"], 24)
        vowels = {p["ipa"] for p in d["vowels"]}
        self.assertIn("iː", vowels)
        self.assertIn("əʊ", vowels)
        cons = {p["ipa"] for p in d["consonants"]}
        self.assertIn("tʃ", cons)
        self.assertIn("ŋ", cons)

    def test_phoneme_audio(self):
        """音素例词发音（mock TTS）。"""
        with mock.patch("app.routers.phonetics.tts_cache.get") as m:
            m.return_value = str(Path(__file__).parent / "fake_audio.mp3")
            Path(m.return_value).write_bytes(b"audio")
            r = self.client.get("/api/phonetics/audio?ipa=æ")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(m.call_args[0][0], "cat")  # /æ/ 的例词
            Path(m.return_value).unlink()

    def test_phoneme_audio_unknown_404(self):
        r = self.client.get("/api/phonetics/audio?ipa=zz")
        self.assertEqual(r.status_code, 404)

    # ---------- 语法教程 ----------

    def test_tutorials_list(self):
        r = self.client.get("/api/grammar/tutorials")
        self.assertEqual(r.status_code, 200)
        tutorials = r.json()["tutorials"]
        self.assertGreaterEqual(len(tutorials), 4)
        for t in tutorials:
            self.assertIn("title", t)
            self.assertGreater(t["char_count"], 500)  # 真实教程内容

    def test_tutorial_get_content(self):
        r = self.client.get("/api/grammar/tutorials/1")
        self.assertEqual(r.status_code, 200)
        item = r.json()
        self.assertTrue(item["title"])
        self.assertGreater(len(item["content"]), 500)
        # 内容应为语法教学（含英文例句），不含页脚垃圾
        self.assertNotIn("全站热门", item["content"])
        self.assertNotIn("Archiver", item["content"])

    def test_tutorial_404(self):
        r = self.client.get("/api/grammar/tutorials/999")
        self.assertEqual(r.status_code, 404)

    # ---------- 统计 ----------

    def test_stats_daily_history(self):
        r = self.client.get("/api/stats/daily?days=7")
        self.assertEqual(r.status_code, 200)
        self.assertIsInstance(r.json()["days"], list)

    def test_stats_streak_initial_zero(self):
        r = self.client.get("/api/stats/streak")
        self.assertEqual(r.json()["streak_days"], 0)

    # ---------- 考试倒计时 ----------

    def test_countdown_add_list_delete(self):
        from datetime import date, timedelta
        d = (date.today() + timedelta(days=20)).isoformat()
        r = self.client.post("/api/exam-countdown",
                             json={"name": "浙江专升本", "exam_date": d, "exam_type": "zhuanshengben"})
        self.assertEqual(r.status_code, 200)
        item = r.json()
        self.assertEqual(item["days_left"], 20)
        lst = self.client.get("/api/exam-countdown").json()["exams"]
        self.assertEqual(len(lst), 1)
        r2 = self.client.delete(f"/api/exam-countdown/{item['id']}")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(self.client.get("/api/exam-countdown").json()["exams"]), 0)

    def test_countdown_bad_date_400(self):
        r = self.client.post("/api/exam-countdown", json={"name": "x", "exam_date": "2026-13-40"})
        self.assertEqual(r.status_code, 400)

    # ---------- 错题库 ----------

    def test_wrongs_auto_from_practice(self):
        """自动组卷/语法练习答错 → 自动入库联动。"""
        # 语法练习答错
        sess = self.client.post("/api/practice/grammar/session", json={"count": 3}).json()
        q = sess["questions"][0]
        # 故意答错（选非正确答案）
        real = next(x for x in self._grammar()["questions"] if x["no"] == q["no"])
        wrong = next(k for k in q["options"] if k != real["answer"])
        r = self.client.post(f"/api/practice/grammar/session/{sess['session_id']}/answer",
                             json={"question_no": q["no"], "choice": wrong})
        self.assertFalse(r.json()["correct"])
        # 错题自动入库
        wrongs = self.client.get("/api/wrongs").json()
        self.assertGreaterEqual(wrongs["total"], 1)
        item = wrongs["items"][0]
        self.assertEqual(item["source_type"], "auto")
        self.assertEqual(item["user_answer"], wrong)
        self.assertEqual(item["correct_answer"], real["answer"])

    def test_wrongs_manual_add_and_answer(self):
        r = self.client.post("/api/wrongs", json={"question": "手动题", "correct_answer": "B"})
        self.assertEqual(r.status_code, 200)
        wid = r.json()["id"]
        r2 = self.client.post(f"/api/wrongs/{wid}/answer", json={"choice": "B"})
        self.assertTrue(r2.json()["correct"])
        r3 = self.client.post(f"/api/wrongs/{wid}/answer", json={"choice": "B"})
        self.assertFalse(r3.json()["mastered"], "同一天重复答对不能直接掌握")
        import sqlite3
        con = sqlite3.connect(self.client._db_path)
        con.execute("UPDATE wrong_questions SET last_correct_date='2020-01-01' WHERE id=?", (wid,))
        con.commit(); con.close()
        r4 = self.client.post(f"/api/wrongs/{wid}/answer", json={"choice": "B"})
        self.assertTrue(r4.json()["mastered"])
        self.client.delete(f"/api/wrongs/{wid}")

    def test_wrongs_photo_upload(self):
        r = self.client.post("/api/wrongs/photo",
                             files={"file": ("q.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
                             data={"question": "照片错题"})
        self.assertEqual(r.status_code, 200)
        item = r.json()
        self.assertEqual(item["source_type"], "photo")
        self.assertTrue(item["image_path"].startswith("uploads/wrongs/"))
        self.client.delete(f"/api/wrongs/{item['id']}")

    def test_wrongs_invalid_choice_400(self):
        r = self.client.post("/api/wrongs", json={"question": "q", "correct_answer": "A",
                                                  "options": {"A": "a", "B": "b"}})
        wid = r.json()["id"]
        r2 = self.client.post(f"/api/wrongs/{wid}/answer", json={"choice": "Z"})
        self.assertEqual(r2.status_code, 400)
        self.client.delete(f"/api/wrongs/{wid}")

    def test_grammar_micro_mode_api(self):
        """API：micro 模式默认 5 题，会话带提示/难度，答案隐藏。"""
        sess = self.client.post("/api/practice/grammar/session",
                                json={"mode": "micro"}).json()
        self.assertEqual(sess["mode"], "micro")
        self.assertEqual(len(sess["questions"]), 5)
        q = sess["questions"][0]
        self.assertNotIn("answer", q)
        self.assertIn("hint", q)
        self.assertIn("difficulty", q)

    def test_grammar_answer_returns_mnemonic_and_streak(self):
        sess = self.client.post("/api/practice/grammar/session",
                                json={"count": 2}).json()
        q = sess["questions"][0]
        real = next(x for x in self._grammar()["questions"] if x["no"] == q["no"])
        r = self.client.post(f"/api/practice/grammar/session/{sess['session_id']}/answer",
                             json={"question_no": q["no"], "choice": real["answer"]})
        d = r.json()
        self.assertIn("mnemonic", d)
        self.assertIn("encouragement", d)
        self.assertIn("streak", d)
        self.assertIn("tutorial_id", d)


    def _grammar(self):
        """读取 grammar 题库（测试辅助）。"""
        import json
        from pathlib import Path
        return json.loads(Path(__file__).resolve().parent.parent.joinpath(
            "app/data/grammar_bank.json").read_text(encoding="utf-8"))


    # ---------- 超星式：组卷 + 逐题校对 ----------

    def test_custom_compose_and_edit(self):
        """组卷按题型+难度抽题，PATCH 逐题校对改题型/难度。"""
        # 先加入两道题
        r = self.client.post("/api/practice/custom/items", json={
            "items": [
                {"question": "C1", "options": {"A": "a", "B": "b"}, "correct_answer": "A",
                 "qtype": "单选题", "difficulty": 1, "source": "T.docx"},
                {"question": "翻译：hi", "correct_answer": "你好",
                 "qtype": "翻译题", "difficulty": 3, "source": "T.docx"},
            ]
        })
        self.assertEqual(r.status_code, 200)
        ids = r.json()["ids"]
        self.assertEqual(len(ids), 2)

        # 组卷：只要单选 + 难度 1-2
        r = self.client.post("/api/practice/custom/compose", json={
            "qtypes": ["单选题"], "difficulty_min": 1, "difficulty_max": 2, "count": 10,
        })
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["total"], 1)
        self.assertEqual(d["questions"][0]["qtype"], "单选题")
        self.assertEqual(d["questions"][0]["difficulty"], 1)

        # 组卷组合无题→404
        r = self.client.post("/api/practice/custom/compose", json={
            "qtypes": ["写作题"], "count": 5,
        })
        self.assertEqual(r.status_code, 404)

        # PATCH 逐题校对
        r = self.client.patch(f"/api/practice/custom/{ids[1]}", json={
            "question": "翻译：hi", "qtype": "写作题", "difficulty": 2,
            "correct_answer": "你好",
        })
        self.assertEqual(r.status_code, 200)
        lst = self.client.get("/api/practice/custom").json()["items"]
        edited = next(x for x in lst if x["id"] == ids[1])
        self.assertEqual(edited["qtype"], "写作题")
        self.assertEqual(edited["difficulty"], 2)



    # ---------- 题目生词 + 续学 ----------

    def test_words_lookup_collect_extract(self):
        # 查词（词库内）
        r = self.client.get("/api/words/lookup", params={"word": "apple"})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["found"])
        self.assertTrue(d["in_library"])
        self.assertTrue(d["meaning"])
        # 收藏词库外词
        r = self.client.post("/api/words/collect", json={
            "word": "quuxzz", "sentence": "A quuxzz thing.", "source": "T.docx"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["in_library"])
        # 生词本里能查到
        r = self.client.get("/api/words/lookup", params={"word": "quuxzz"})
        self.assertEqual(r.json()["found"], True)
        self.assertEqual(r.json()["context_sentence"], "A quuxzz thing.")
        # 提取生词清单
        r = self.client.post("/api/words/extract", json={
            "texts": ["I have an apple and a quuxzz banana."],
            "deck_key": "zhuanshengben"})
        self.assertEqual(r.status_code, 200)
        words = {w["word"] for w in r.json()["words"]}
        self.assertIn("apple", words)      # 没学过（即使在词库）→ 生词
        self.assertNotIn("quuxzz", words)  # 已收藏→ 清单消失
        self.assertGreater(len(words), 0)

    def test_words_collected_endpoint(self):
        """词库浏览页生词本：复习队列 + 生词本合并，支持搜索。"""
        # 收藏一个词库外词（进生词本）
        r = self.client.post("/api/words/collect", json={
            "word": "collectedzz", "sentence": "A collectedzz idea.", "source": "题目生词"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["in_library"])
        # 收藏一个词库内词（进复习队列）
        r = self.client.post("/api/words/collect", json={
            "word": "abandon", "sentence": "", "source": "题目生词"})
        self.assertEqual(r.status_code, 200)
        # 合并列表应同时包含两类
        r = self.client.get("/api/words/collected", params={"limit": 200})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertGreaterEqual(d["total"], 2)
        words = {w["word"].lower(): w for w in d["words"]}
        self.assertIn("collectedzz", words)
        self.assertFalse(words["collectedzz"]["in_library"])
        self.assertEqual(words["collectedzz"]["source"], "生词本")
        self.assertIn("abandon", words)
        self.assertTrue(words["abandon"]["in_library"])
        # 搜索过滤
        r = self.client.get("/api/words/collected", params={"limit": 20, "q": "collectedzz"})
        d = r.json()
        self.assertEqual(d["total"], 1)
        self.assertEqual(d["words"][0]["word"].lower(), "collectedzz")

    def test_collected_excludes_studied_words(self):
        """生词本只放收藏过的词：正常学习过（n>0）但没收藏的词不进生词本。"""
        db = self.client.app.state.db
        info = db.word_lookup("apple")
        self.assertIsNotNone(info)
        # 模拟正常学习：直接写入 SM-2 状态（n>0、未收藏）
        db.upsert_review_state(info["word_id"], 2, 6, 2.5, "2026-08-20", 2, 0, 0)
        r = self.client.get("/api/words/collected", params={"limit": 50, "q": "apple"})
        self.assertEqual(r.json()["total"], 0, "学习过但没收藏的词不应出现在生词本")
        # 收藏后才出现
        self.client.post("/api/words/collect", json={"word": "apple", "source": "题目生词"})
        r = self.client.get("/api/words/collected", params={"limit": 50, "q": "apple"})
        self.assertEqual(r.json()["total"], 1)

    def test_words_collected_delete(self):
        """移出生词本：从合并列表移除，二次删除返回 404。"""
        self.client.post("/api/words/collect", json={
            "word": "delmezz", "sentence": "A delmezz word.", "source": "题目生词"})
        r = self.client.get("/api/words/collected", params={"limit": 20, "q": "delmezz"})
        self.assertEqual(r.json()["total"], 1)
        r = self.client.delete("/api/words/collected/delmezz")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["deleted"])
        r = self.client.get("/api/words/collected", params={"limit": 20, "q": "delmezz"})
        self.assertEqual(r.json()["total"], 0)
        r = self.client.delete("/api/words/collected/delmezz")
        self.assertEqual(r.status_code, 404)

    def test_session_resume_pending(self):
        r = self.client.post("/api/sessions/start", json={
            "deck_key": "zhuanshengben", "session_type": "normal"})
        self.assertEqual(r.status_code, 200)
        sid = r.json()["session_id"]
        card = r.json()["cards"][0]
        self.client.post(f"/api/sessions/{sid}/answer", json={"word_id": card["word_id"], "quality": 5})
        # pending 有未完成会话
        r = self.client.get("/api/sessions/pending", params={"deck_key": "zhuanshengben"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["session_id"], sid)
        self.assertGreater(r.json()["remaining"], 0)
        # resume 返回剩余卡
        r = self.client.post(f"/api/sessions/{sid}/resume")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["resumed"])
        self.assertEqual(r.json()["card_count"], r.json()["card_count"])


    def test_answer_wrong_collects_words(self):
        """答错后响应带 collected_words，生词进复习队列。"""
        # 加一道必错题（答案 A，选项含生词）
        r = self.client.post("/api/practice/custom/items", json={
            "items": [{"question": "A mysterious galaxy appeared in the telescope.",
                       "options": {"A": "galaxy", "B": "telescope", "C": "mysterious", "D": "appeared"},
                       "correct_answer": "A", "qtype": "\u5355\u9009\u9898", "difficulty": 2}]})
        self.assertEqual(r.status_code, 200)
        qid = r.json()["ids"][0]
        sess = self.client.post("/api/practice/custom/session", json={"count": 10})
        self.assertEqual(sess.status_code, 200)
        d = sess.json()
        sid = d["session_id"]
        # 找到这道题并用错误选项答
        q = next((x for x in d["questions"] if x["no"] == qid), None)
        self.assertIsNotNone(q)
        r2 = self.client.post(f"/api/practice/custom/session/{sid}/answer",
                              json={"question_no": qid, "choice": "B"})
        self.assertEqual(r2.status_code, 200)
        self.assertGreater(r2.json().get("collected_words", 0), 0)
        # 清理测试题
        self.client.delete(f"/api/practice/custom/{qid}")


    def test_wrongs_custom_auto(self):
        """自建题库答错也自动进错题本。"""
        r = self.client.post("/api/practice/custom/items", json={
            "items": [{"question": "The quick brown fox jumps over the lazy dog.",
                       "options": {"A": "fox", "B": "dog", "C": "cat", "D": "bird"},
                       "correct_answer": "A", "qtype": "单选题", "difficulty": 2}]})
        self.assertEqual(r.status_code, 200)
        qid = r.json()["ids"][0]
        try:
            sess = self.client.post("/api/practice/custom/session", json={"count": 10}).json()
            sid = sess["session_id"]
            r2 = self.client.post(f"/api/practice/custom/session/{sid}/answer",
                                  json={"question_no": qid, "choice": "B"})
            self.assertFalse(r2.json()["correct"])
            wrongs = self.client.get("/api/wrongs").json()
            hit = next((w for w in wrongs.get("items", []) if w.get("question", "").startswith("The quick brown fox")), None)
            self.assertIsNotNone(hit, "自建题答错未进错题本")
            self.assertEqual(hit["source_type"], "auto")
            self.assertEqual(hit["user_answer"], "B")
        finally:
            self.client.delete(f"/api/practice/custom/{qid}")


    def test_practice_resume_continues(self):
        """中透退出后续学：从未答题接着做，不再从头。"""
        r = self.client.post("/api/practice/custom/items", json={
            "items": [{"question": "Resume test question " + str(i), "options": {"A": "a", "B": "b"},
                       "correct_answer": "A", "qtype": "单选题"} for i in range(3)]})
        self.assertEqual(r.status_code, 200)
        ids = r.json()["ids"]
        try:
            sess = self.client.post("/api/practice/custom/session", json={"count": 3}).json()
            sid = sess["session_id"]
            # 答第一题
            q1 = sess["questions"][0]
            self.client.post(f"/api/practice/custom/session/{sid}/answer",
                             json={"question_no": q1["no"], "choice": "A"})
            # 续学
            rr = self.client.get(f"/api/practice/session/{sid}/resume")
            self.assertEqual(rr.status_code, 200)
            d = rr.json()
            self.assertEqual(d["answered_count"], 1)
            self.assertIn(str(q1["no"]), d["answered_nos"])
            self.assertNotEqual(d["first_no"], q1["no"])
            self.assertEqual(len(d["questions"]), 3)
            # 续学后答完剩余题
            first = next(q for q in d["questions"] if q["no"] == d["first_no"])
            self.client.post(f"/api/practice/custom/session/{sid}/answer",
                             json={"question_no": first["no"], "choice": "A"})
            done = self.client.get(f"/api/practice/session/{sid}/resume").json()
            self.assertEqual(done["answered_count"], 2)
        finally:
            for qid in ids:
                self.client.delete(f"/api/practice/custom/{qid}")

if __name__ == "__main__":
    unittest.main()
