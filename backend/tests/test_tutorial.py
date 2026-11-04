# -*- coding: utf-8 -*-
"""教程结构化引擎测试：长文本 → ADHD 知识卡片。"""
import unittest

from app.core.tutorial import build_lesson, _split_en_cn, lesson_stats

TEXT = """1、 当以there, here, out , in , up , down, away 等副词开头的句子，
可构成倒装句，只把副词放在句首。
So easy was the work that they finished it in a few days. 这工作太简单，他们几天就完成了。
2、以so, neither, nor 开头的句子。
You can ride a bike. So can I. 你会骑车，我也会。
3、Only 加状语置于句首。
Only then did I realize I was wrong. 那时我才意识到我错了。"""


class TestLessonBuilder(unittest.TestCase):
    def test_section_and_example_detection(self):
        cards = build_lesson(TEXT)
        types = [c["type"] for c in cards]
        self.assertIn("section", types)
        self.assertIn("example", types)
        self.assertIn("text", types)

    def test_section_count(self):
        cards = build_lesson(TEXT)
        secs = [c for c in cards if c["type"] == "section"]
        self.assertGreaterEqual(len(secs), 3)

    def test_example_split_en_cn(self):
        cards = build_lesson(TEXT)
        ex = next(c for c in cards if c["type"] == "example")
        self.assertTrue(ex["en"])
        self.assertTrue(ex["cn"])

    def test_split_en_cn_direct(self):
        en, cn = _split_en_cn("So easy was the work that they finished it in a few days. 这工作太简单，他们几天就完成了。")
        self.assertIn("So easy was the work", en)
        self.assertIn("这工作太简单", cn)

    def test_stats(self):
        cards = build_lesson(TEXT)
        st = lesson_stats(cards)
        self.assertGreaterEqual(st["examples"], 3)
        self.assertGreaterEqual(st["sections"], 3)




class TestFollowOptions(unittest.TestCase):
    """带教跟做：fill 填空 → 4 选 1 选择题（答案必在选项中）。"""

    def test_hint_candidates(self):
        from app.core.tutorial import _opt_hint_candidates
        self.assertEqual(_opt_hint_candidates("可选：Luck / Luckily"), ["Luck", "Luckily"])
        self.assertEqual(_opt_hint_candidates("可选：填 What / How"), ["What", "How"])
        self.assertEqual(_opt_hint_candidates("可选：A number of / The number of"), ["A number of", "The number of"])
        self.assertEqual(_opt_hint_candidates("照上面刚讲的例句填"), [])

    def test_follow_options_four_with_answer(self):
        from app.core.tutorial import _follow_options
        cases = [
            ("me", "照上面刚讲的例句填"),
            ("Luckily", "可选：Luck / Luckily"),
            ("careful; carefully", "可选：care / careful"),
            ("mice", "可选：mouse"),
            ("minutes'", "可选：minute"),
            ("the others", "照上面刚讲的例句填"),
            ("shall we", "可选：填反意疑问"),
            ("an", "可选：a / an"),
            ("needn't", "照上面刚讲的例句填"),
        ]
        for ans, hint in cases:
            opts = _follow_options(ans, hint)
            self.assertEqual(len(opts), 4, (ans, opts))
            self.assertIn(ans, list(opts.values()), (ans, opts))
            self.assertEqual(len(set(v.lower() for v in opts.values())), 4, (ans, opts))

    def test_all_coach_follows_are_choice(self):
        """CEO 拍板(2026-09): 教程内跟做练习(follow)全线下线 → 卡流不得再出现。"""
        import json
        from pathlib import Path
        from app.core.tutorial import build_coach_lesson
        data = json.loads(Path("app/data/grammar_tutorials.json").read_text(encoding="utf-8"))
        n_follow = 0
        n_dyn = 0
        n_mistake = 0
        for t in data["tutorials"]:
            if not t.get("teach"):
                continue
            for c in build_coach_lesson(t):
                if c["type"] == "follow":
                    n_follow += 1
                elif c["type"] == "dyn":
                    n_dyn += 1
                elif c["type"] == "mistake":
                    n_mistake += 1
        self.assertEqual(n_follow, 0, "follow 跟做卡应已下线(数据保留, 不生成卡)")
        # 教程 2.0: 每篇都有 gramviz 动态演示卡 + 常见错误展示卡
        self.assertGreaterEqual(n_dyn, 1)
        self.assertGreaterEqual(n_mistake, 1)




class TestFollowMeta(unittest.TestCase):
    """阶段二：每个错误选项带误概念标签 + 错因文案，答案项为空。"""

    def test_follow_build_meta(self):
        from app.core.tutorial import _follow_build
        fb = _follow_build("me", "照上面刚讲的例句填")
        self.assertEqual(len(fb["options"]), 4)
        self.assertEqual(len(fb["meta"]), 4)
        tags = [v["tag"] for v in fb["meta"].values()]
        whys = [v["why"] for v in fb["meta"].values()]
        # 答案项标签为空
        self.assertEqual(fb["meta"]["A"]["tag"], "")
        # 其余项都有标签和错因
        for k in ("B", "C", "D"):
            self.assertTrue(fb["meta"][k]["tag"])
            self.assertTrue(fb["meta"][k]["why"])
        # 具体文案质量：I 是主格
        self.assertIn("主格", fb["meta"]["B"]["why"])

    def test_all_follows_have_meta(self):
        """CEO 拍板(2026-09): follow 卡已下线 → 卡流不生成; _follow_build 引擎单测另由 test_follow_build_meta 覆盖。"""
        import json
        from pathlib import Path
        from app.core.tutorial import build_coach_lesson
        data = json.loads(Path("app/data/grammar_tutorials.json").read_text(encoding="utf-8"))
        n = 0
        for t in data["tutorials"]:
            if not t.get("teach"):
                continue
            for c in build_coach_lesson(t):
                if c["type"] == "follow":
                    n += 1
        self.assertEqual(n, 0, "follow 卡已下线(数据保留在 JSON, 前端/lesson 均不产出)")


if __name__ == "__main__":
    unittest.main()
