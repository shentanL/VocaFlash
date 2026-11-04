# -*- coding: utf-8 -*-
p = r'backend/tests/test_question_parser.py'
t = open(p, encoding='utf-8').read()
anchor = "    def test_match_bank(self):"
new = '''    def test_split_extracts_shared_context(self):
        """整面阅读/完形：首题前的原文提取为 context，题干不再吞材料。"""
        text = ("Passage: The sun is a star at the center of our solar system. "
                "It is a nearly perfect sphere of hot plasma, heated to incandescence "
                "by nuclear fusion reactions in its core.\\n\\n"
                "1. What is the sun?\\nA. A planet B. A star C. A moon D. A comet\\n\\n"
                "2. How does the sun radiate energy?\\nA. As sound B. As light C. As wind D. As water")
        r = question_parser.split_questions(text)
        self.assertEqual(len(r), 2)
        self.assertEqual(r[0]["question"], "What is the sun?")
        self.assertIn("The sun is a star", r[0].get("context", ""))
        self.assertEqual(r[1]["context"], r[0]["context"])

''' + anchor
assert anchor in t
t = t.replace(anchor, new, 1)
open(p, 'w', encoding='utf-8').write(t)
print('parser ctx test added')
