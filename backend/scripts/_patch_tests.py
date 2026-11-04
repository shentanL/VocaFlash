# -*- coding: utf-8 -*-
import io
P = r"tests\test_tutorial.py"
src = io.open(P, encoding="utf-8").read()
extra = '''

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
                    self.assertFalse(c.get("fill"), (c,))
                    opts = c.get("options") or {}
                    self.assertGreaterEqual(len(opts), 4, c)
                    self.assertIn(c["answer"], list(opts.values()), c)
                    self.assertEqual(len(set(v.lower() for v in opts.values())), 4, c)
        self.assertGreaterEqual(n, 150)

'''
assert "if __name__" in src
src = src.replace('if __name__ == "__main__":', extra + '\nif __name__ == "__main__":', 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("test appended")
