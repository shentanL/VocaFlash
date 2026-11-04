# -*- coding: utf-8 -*-
import io
P = r"tests\test_tutorial.py"
src = io.open(P, encoding="utf-8").read()
extra = '''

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
                    meta = c.get("meta") or {}
                    self.assertEqual(len(meta), len(c.get("options") or {}), c)
                    for k, v in meta.items():
                        opt = c["options"][k]
                        if opt == c["answer"]:
                            self.assertEqual(v["tag"], "", c)
                        else:
                            self.assertTrue(v["tag"], (c["q"], opt))
                            self.assertTrue(v["why"], (c["q"], opt))
        self.assertGreaterEqual(n, 150)

'''
assert "if __name__" in src
src = src.replace('if __name__ == "__main__":', extra + '\nif __name__ == "__main__":', 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("tests added")
