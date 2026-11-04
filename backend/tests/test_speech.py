# -*- coding: utf-8 -*-
"""发音模块测试：MFCC 特征评分（合成音频，离线可测）+ TTS 缓存逻辑。
真实 edge-tts 网络合成单独冒烟验证，不进入测试套件。
"""
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from app.core.speech import score_from_audio, TtsCache


def make_wav(path: str, freq: float, duration: float = 1.0, sr: int = 16000):
    """生成纯音 wav 测试文件。"""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    data = (0.3 * np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
    return path


class TestPronunciationScoring(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _wav(self, name: str, freq: float, duration: float = 1.0) -> str:
        return make_wav(str(Path(self.tmpdir.name) / name), freq, duration)

    def test_identical_audio_scores_high(self):
        a = self._wav("a.wav", 440)
        res = score_from_audio(a, a)
        self.assertGreater(res["score"], 85)  # 同音频自比应接近满分
        self.assertEqual(res["mic_level"], 5)  # 多邻国式麦克风分级

    def test_unrelated_frequencies_score_low(self):
        a = self._wav("a.wav", 440)
        b = self._wav("b.wav", 880)
        res = score_from_audio(a, b)
        self.assertLess(res["score"], 60)
        self.assertLessEqual(res["mic_level"], 2)

    def test_score_within_range(self):
        a = self._wav("a.wav", 440)
        b = self._wav("b.wav", 660)
        res = score_from_audio(a, b)
        self.assertTrue(0 <= res["score"] <= 100)

    def test_score_returns_feedback_fields(self):
        a = self._wav("a.wav", 440, duration=1.2)
        res = score_from_audio(a, a)
        self.assertIn("duration_s", res)
        self.assertIn("ref_duration_s", res)
        self.assertIn("mfcc_distance", res)
        self.assertIn("mic_level", res)
        self.assertGreater(res["duration_s"], 0)

    def test_similar_frequency_scores_mid(self):
        a = self._wav("a.wav", 440)
        b = self._wav("b.wav", 460)  # 接近但不相同
        res = score_from_audio(a, b)
        self.assertGreater(res["score"], 60)


class TestTtsCache(unittest.TestCase):
    def test_cache_key_by_word_and_voice(self):
        cache = TtsCache(synth_fn=lambda word, voice, rate, out: Path(out).write_bytes(b"x"))
        with tempfile.TemporaryDirectory() as td:
            cache.dir = Path(td)
            p1 = cache.get("hello", "en-US-JennyNeural")
            p2 = cache.get("hello", "en-US-JennyNeural")
            p3 = cache.get("hello", "en-US-GuyNeural")
            self.assertEqual(p1, p2)          # 同词同音色 → 复用
            self.assertNotEqual(p1, p3)       # 不同音色 → 不同文件
            self.assertTrue(Path(p1).exists())

    def test_cache_rate_separates_files(self):
        """慢速与常速是不同合成（多邻国式慢速跟读）。"""
        cache = TtsCache(synth_fn=lambda word, voice, rate, out: Path(out).write_bytes(b"x"))
        with tempfile.TemporaryDirectory() as td:
            cache.dir = Path(td)
            p1 = cache.get("hello", "en-US-JennyNeural", "+0%")
            p2 = cache.get("hello", "en-US-JennyNeural", "-30%")
            self.assertNotEqual(p1, p2)

    def test_cache_reuses_existing_file_without_resynth(self):
        calls = []
        def fake_synth(word, voice, rate, out):
            calls.append(word)
            Path(out).write_bytes(b"audio")
        cache = TtsCache(synth_fn=fake_synth)
        with tempfile.TemporaryDirectory() as td:
            cache.dir = Path(td)
            cache.get("hello", "v1")
            cache.get("hello", "v1")
        self.assertEqual(len(calls), 1)  # 第二次命中缓存，未重新合成

    def test_filename_is_sanitized(self):
        cache = TtsCache(synth_fn=lambda word, voice, rate, out: Path(out).write_bytes(b"x"))
        with tempfile.TemporaryDirectory() as td:
            cache.dir = Path(td)
            p = cache.get("don't_stop", "en-US-JennyNeural")
            self.assertFalse(Path(p).name.startswith("don't"))  # 特殊字符被清洗


if __name__ == "__main__":
    unittest.main()


class TestSentenceScoring(unittest.TestCase):
    """句子级跟读评分：text 参数 → 整句 TTS 合成参考音（离线 mock）。"""

    def test_score_pronunciation_accepts_text(self):
        from unittest import mock
        from app.core import speech as speech_mod
        from app.core.speech import score_pronunciation

        tmpdir = tempfile.TemporaryDirectory()

        def fake_get(word, voice="en-US-JennyNeural", rate="+0%"):
            out = str(Path(tempfile.mkstemp(suffix=".wav")[1]))
            make_wav(out, 440, duration=1.0)
            return out

        with mock.patch.object(speech_mod.tts_cache, "get", side_effect=fake_get):
            user = make_wav(str(Path(tmpdir.name) / "user.wav"), 440, duration=1.0)
            r = score_pronunciation(user, text="This is a test sentence.", voice="en-US-JennyNeural")
            self.assertIn("score", r)
            self.assertTrue(0 <= r["score"] <= 100)
        tmpdir.cleanup()

    def test_score_pronunciation_requires_text_or_word(self):
        from app.core.speech import score_pronunciation
        with self.assertRaises(ValueError):
            score_pronunciation("whatever.wav", text="   ")
