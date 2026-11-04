# -*- coding: utf-8 -*-
"""文档内容识别（docx/pdf/txt -> 拆题）测试。"""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from app.core import doc_reader, question_parser


def make_docx(lines):
    """构造一个最简 docx（含 word/document.xml）。

    lines 支持两种元素：
      - str：普通段落（无首行缩进）
      - (str, indent)：indent 为 True 时给 <w:p> 加 w:ind firstLine="420"（首行缩进）
    """
    buf = io.BytesIO()
    z = zipfile.ZipFile(buf, "w")
    paras = []
    for item in lines:
        if isinstance(item, tuple):
            line, indented = item
        else:
            line, indented = item, False
        safe = line.replace("&", "&amp;").replace("<", "&lt;")
        ind_xml = ' <w:ind w:firstLine="420" w:firstLineChars="0"/>' if indented else ""
        paras.append(f"<w:p><w:pPr>{ind_xml}</w:pPr><w:r><w:t>{safe}</w:t></w:r></w:p>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>" + "".join(paras) + "</w:body></w:document>"
    )
    z.writestr("word/document.xml", xml)
    z.close()
    return buf.getvalue()


class TestDocReader(unittest.TestCase):
    def test_docx_text_extracts_lines(self):
        data = make_docx(["Week 1 Day 1", "选择题", "1. The book ___ is mine.",
                          "A. lying  B. laying  C. lie  D. lies"])
        text = doc_reader.docx_text(data)
        self.assertIn("Week 1 Day 1", text)
        self.assertIn("The book ___ is mine.", text)
        self.assertIn("A. lying", text)

    def test_docx_split_questions(self):
        data = make_docx([
            "1. The book ___ is mine.",
            "A. lying  B. laying  C. lie  D. lies",
            "2. She ___ to school every day.",
            "A. go  B. goes  C. going  D. gone",
        ])
        text = doc_reader.docx_text(data)
        qs = question_parser.split_questions(text)
        self.assertGreaterEqual(len(qs), 2)
        first = qs[0]
        self.assertEqual(first["question"], "The book ___ is mine.")
        self.assertEqual(list(first["options"].keys()), ["A", "B", "C", "D"])

    def test_extract_text_unsupported(self):
        self.assertEqual(doc_reader.extract_text("a.xyz", b"123"), "")
        self.assertEqual(doc_reader.extract_text("a.txt", "hello".encode()), "hello")

    def test_unescape_entities(self):
        data = make_docx(['He said "hi" & left.'])
        text = doc_reader.docx_text(data)
        self.assertIn('He said "hi" & left.', text)


class TestParseDocApi(unittest.TestCase):
    """/api/practice/custom/parse-doc 接口测试。"""

    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from app.main import create_app
        cls.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        cls.tmp.close()
        cls.client = TestClient(create_app(cls.tmp.name))
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        import os
        try:
            os.unlink(cls.tmp.name)
        except OSError:
            pass

    def test_parse_doc_returns_questions(self):
        data = make_docx([
            "1. The book ___ is mine.",
            "A. lying  B. laying  C. lie  D. lies",
            "2. She ___ to school.",
            "A. go  B. goes  C. going  D. gone",
        ])
        r = self.client.post(
            "/api/practice/custom/parse-doc",
            files={"file": ("Day 1.docx", data,
                            "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertGreaterEqual(d["count"], 2)
        self.assertEqual(d["source"], "Day 1.docx")
        self.assertTrue(all("question" in q and "options" in q for q in d["questions"]))

    def test_parse_doc_unsupported(self):
        r = self.client.post(
            "/api/practice/custom/parse-doc",
            files={"file": ("a.xyz", b"123", "application/octet-stream")},
        )
        self.assertEqual(r.status_code, 400)


class TestSplitDocument(unittest.TestCase):
    """split_document：大题干/小题分离 + 完形/翻译。"""

    DOC = """选择题
1. The book ___ is mine.
A. lying  B. laying  C. lie  D. lies
阅读理解
Passage 1
Cats are very popular pets. They are quiet and clean.
People like them because they are independent.
11. Why do people like cats?
A. quiet  B. noisy  C. tall  D. slow
12. Cats are very ___ pets.
A. wild  B. popular  C. ugly  D. rare
翻译
1. I am happy to see you.
2. Good morning.
"""

    def test_reading_passage_separated_as_context(self):
        qs = question_parser.split_document(self.DOC)
        by_no = {q.get("no"): q for q in qs}
        q11 = by_no.get(11)
        self.assertIsNotNone(q11)
        # 大题干（文章）进 context，小题独立
        self.assertEqual(q11["question"], "Why do people like cats?")
        self.assertIn("Cats are very popular pets.", q11.get("context", ""))
        self.assertEqual(list(q11["options"].keys()), ["A", "B", "C", "D"])
        # 选择第 1 题无 context（翻译区也有编号 1，按题干定位）
        q1 = next(q for q in qs if q["question"] == "The book ___ is mine.")
        self.assertNotIn("context", q1)

    def test_translation_kept_as_no_option_questions(self):
        qs = question_parser.split_document(self.DOC)
        trans = [q for q in qs if q["no"] in (1, 2) and not q["options"]]
        self.assertEqual(len(trans), 2)
        self.assertIn("I am happy to see you.", trans[0]["question"])

    def test_cloze_blank_mapping(self):
        doc = """完形填空
There are lots of 1 ways to raise awareness. Usually the 2 the idea is, the more it gets noticed.
A. cleverer B. older C. stranger D. simpler
A. good B. bad C. big D. small
"""
        qs = question_parser.split_document(doc)
        self.assertGreaterEqual(len(qs), 1)
        first = qs[0]
        self.assertEqual(first["question"], "第 1 空")
        self.assertEqual(first["options"]["A"], "cleverer")
        self.assertIn("There are lots of", first.get("context", ""))


class TestParseAnswers(unittest.TestCase):
    """答案解析文档解析 + 答案导入接口。"""

    ANS = """选择题
1、[答案] D. considered
[注释] considered 考虑; admit 承认; absorb 吸收。
2、[答案] C. consent
同意
阅读题
11. B 细节理解题。根据最后一段可知。
12. D 主旨大意题。
完形填空
C 考查形容词。整体推理。
A 考查动词。细节理解。
"""

    def test_parse_answers_formats(self):
        from app.core import answer_parser
        ans = answer_parser.parse_answers(self.ANS)
        self.assertEqual(len(ans), 6)
        self.assertEqual(ans[0]["no"], 1)
        self.assertEqual(ans[0]["answer"], "D")
        self.assertIn("considered", ans[0]["explanation"])
        self.assertEqual(ans[2]["no"], 11)
        self.assertEqual(ans[2]["answer"], "B")
        self.assertEqual(ans[4]["no"], None)  # 完形无题号
        self.assertEqual(ans[4]["answer"], "C")

    def test_apply_answers_fills_questions(self):
        from fastapi.testclient import TestClient
        from app.main import create_app
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        try:
            with TestClient(create_app(tmp.name)) as client:
                client.post("/api/practice/custom/items", json={"items": [
                    {"question": "Q1", "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "source": "Day 1.docx"},
                    {"question": "Q2", "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "source": "Day 1.docx"},
                ]})
                ans_doc = make_docx(["选择题",
                                     "1、[答案] D. x",
                                     "2、[答案] B. y"])
                r = client.post("/api/practice/custom/apply-answers",
                                data={"source": "Day 1.docx"},
                                files={"file": ("ans.docx", ans_doc,
                                                "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
                self.assertEqual(r.status_code, 200)
                d = r.json()
                self.assertEqual(d["matched"], 2)
                items = client.get("/api/practice/custom").json()["items"]
                self.assertEqual({i["correct_answer"] for i in items}, {"D", "B"})
        finally:
            import os
            try:
                os.unlink(tmp.name)
            except OSError:
                pass


class TestSimplifyExplanation(unittest.TestCase):
    """简洁解析生成：把词典式长解析压缩成 ADHD 友好的一两句。"""

    def test_choice_dictionary_dump_compressed(self):
        from app.core import answer_parser
        raw = "considered [注释] considered 考虑; admit 承认; absorb 吸收。 [注意]acknowledge 1) (=agree) 承认, 供认; A. He acknowledged his mistake."
        out = answer_parser.simplify_explanation(raw, "D")
        self.assertIn("considered 考虑", out)
        self.assertNotIn("[注意]", out)
        self.assertNotIn("acknowledge 1)", out)
        self.assertTrue(out.startswith("选 D"))

    def test_cuts_trailing_sections(self):
        from app.core import answer_parser
        raw = "D 考查动词。句意…。 四、翻译 参考译文 1. 只有耐心坚守目标。"
        out = answer_parser.simplify_explanation(raw, "D")
        self.assertIn("考查动词", out)
        self.assertTrue(out.startswith("选 D"))
        self.assertNotIn("四、翻译", out)
        self.assertNotIn("参考译文", out)


class TestIndentAndParagraphs(unittest.TestCase):
    """首行缩进识别 + 段落保持（不再把 3 段拆成 5-6 段）。"""

    def test_docx_text_marks_first_line_indent(self):
        data = make_docx([
            ("First paragraph with indent.", True),
            "1. Question line stays separate.",
        ])
        text = doc_reader.docx_text(data)
        lines = text.split("\n")
        self.assertTrue(lines[0].startswith("\u3000\u3000First paragraph"))
        # 题号行（数字开头）不能被并入缩进段
        self.assertEqual(lines[1], "1. Question line stays separate.")

    def test_docx_text_keeps_each_paragraph_line(self):
        # 提取层不合并：每个 <w:p> 一行（带缩进标记）；续行合并发生在解析 passage 时
        data = make_docx([
            ("If we take a close look at language learners, we may discover a few techniques.", True),
            "First of all, successful language learners are independent learners.",
            ("Successful language learning is active learning.", True),
            "11. Why do people like cats?",
            "A. quiet  B. noisy  C. tall  D. slow",
        ])
        text = doc_reader.docx_text(data)
        lines = text.split("\n")
        self.assertEqual(len(lines), 5)
        self.assertTrue(lines[0].startswith("\u3000\u3000If we take"))
        self.assertEqual(lines[1], "First of all, successful language learners are independent learners.")
        self.assertTrue(lines[2].startswith("\u3000\u3000Successful language learning"))

    def test_split_document_preserves_paragraphs_and_indent(self):
        data = make_docx([
            "阅读理解",
            "Passage 1",
            ("If we take a close look at language learners, we may discover a few techniques.", True),
            "First of all, successful language learners are independent learners.",
            ("Successful language learning is active learning.", True),
            ("Finally, successful language learners are learners with a purpose.", True),
            "11. Why do people like cats?",
            "A. quiet  B. noisy  C. tall  D. slow",
        ])
        text = doc_reader.docx_text(data)
        qs = question_parser.split_document(text)
        q11 = next(q for q in qs if q.get("no") == 11)
        ctx = q11["context"]
        paras = ctx.split("\n")
        self.assertEqual(len(paras), 3)
        self.assertTrue(all(p.startswith("\u3000\u3000") for p in paras))
        self.assertIn("techniques. First of all, successful language learners",
                      paras[0])

    def test_split_document_cloze_keeps_paragraph_breaks(self):
        data = make_docx([
            "完形填空",
            ("There are lots of 1 ways to raise awareness. Usually the 2 the idea is.", True),
            ("Baptiste is biking across Europe, surviving 3 on discarded food.", True),
            "A. cleverer B. older C. stranger D. simpler",
            "A. good B. bad C. big D. small",
            "A. run B. walk C. fly D. swim",
        ])
        text = doc_reader.docx_text(data)
        qs = question_parser.split_document(text)
        first = qs[0]
        paras = first["context"].split("\n")
        self.assertGreaterEqual(len(paras), 2)
        self.assertIn("There are lots of", paras[0])
        self.assertIn("Baptiste is biking", paras[1])


class TestParagraphIndentApi(unittest.TestCase):
    """/api/practice/custom/parse-doc 段落与缩进随接口返回。"""

    def test_parse_doc_keeps_paragraphs(self):
        from fastapi.testclient import TestClient
        from app.main import create_app
        import tempfile, os
        tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        tmp.close()
        try:
            with TestClient(create_app(tmp.name)) as client:
                data = make_docx([
                    "阅读理解",
                    "Passage 1",
                    ("If we take a close look at language learners.", True),
                    "First of all, successful learners are independent.",
                    ("Successful language learning is active learning.", True),
                    ("Finally, successful learners have a purpose.", True),
                    "11. Why do people like cats?",
                    "A. quiet  B. noisy  C. tall  D. slow",
                ])
                r = client.post(
                    "/api/practice/custom/parse-doc",
                    files={"file": ("Day 1.docx", data,
                                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                )
                self.assertEqual(r.status_code, 200)
                d = r.json()
                q11 = next(q for q in d["questions"] if q.get("no") == 11)
                self.assertIn("First of all", q11["context"])
                self.assertIn("\u3000\u3000", q11["context"])
                self.assertEqual(len(q11["context"].split("\n")), 3)
        finally:
            try:
                os.unlink(tmp.name)
            except OSError:
                pass


class TestCommaOptionSeparator(unittest.TestCase):
    """选项行容忍逗号写法：B, acrophobia 应解析为独立选项，不再并进上一项。"""

    def test_split_questions_handles_comma_options(self):
        doc = """阅读理解
Passage 1
Cats are popular pets.
16. A person who is afraid of cats is most likely to have_____.
A. homophobia
B, acrophobia
C. zoophobia
D. claustrophobia
"""
        qs = question_parser.split_document(doc)
        q16 = next(q for q in qs if q.get("no") == 16)
        self.assertEqual(q16["options"], {
            "A": "homophobia", "B": "acrophobia",
            "C": "zoophobia", "D": "claustrophobia"})
        self.assertNotIn("B,", q16["options"]["A"])

    def test_cloze_handles_comma_options(self):
        doc = """完形填空
There are 1 ways to raise awareness.
A. cleverer B. older C. stranger D. simpler
A. good, B. bad, C. big, D. small
"""
        qs = question_parser.split_document(doc)
        by_q = {q["question"]: q for q in qs}
        self.assertIn("第 1 空", by_q)
        self.assertEqual(by_q["第 1 空"]["options"]["A"], "cleverer")
        self.assertEqual(by_q["第 2 空"]["options"]["B"], "bad")


class TestDay2StyleDoc(unittest.TestCase):
    """Day 2 风格文档：小节标题嵌在选项行尾、翻译题保留、漏分隔符选项。"""

    DOC = """选择题
1. She was afraid she would lose her seat.
A. ticket B. place C. seat D. connection
2. More than one-third live in California.
A. previously B. predominantly C practically D. permanently
阅读理解
Passage 1
Cats are popular pets.
1. Why do people like cats?
A. quiet  B. noisy  C. tall  D. slow
D. they are lazy. Passage 2
Acting is an overcrowded profession.
2. Acting is a profession ____.
A. sought by many B. for slim people C. well paid D. rare
四、翻译 他希望自己参加了会议。
我们必须充分利用资源。
"""

    def test_embedded_section_headers_split(self):
        qs = question_parser.split_document(self.DOC)
        # Passage 2 独立成节：它的题干不再挂 Passage 1 的 context
        acting = [q for q in qs if "Acting is a profession" in q.get("question", "")]
        self.assertEqual(len(acting), 1)
        self.assertIn("Acting is an overcrowded profession.", acting[0].get("context", ""))
        cats = [q for q in qs if "Why do people like cats" in q.get("question", "")]
        self.assertIn("Cats are popular pets.", cats[0].get("context", ""))

    def test_translation_questions_preserved(self):
        qs = question_parser.split_document(self.DOC)
        trans = [q for q in qs if not q.get("options") and q.get("question", "").strip().endswith("。")]
        self.assertEqual(len(trans), 2)
        self.assertIn("他希望自己参加了会议", trans[0]["question"])
        self.assertIn("我们必须充分利用资源", trans[1]["question"])

    def test_missing_separator_option_recovered(self):
        qs = question_parser.split_document(self.DOC)
        q = next(q for q in qs if "More than one-third" in q.get("question", ""))
        self.assertEqual(q["options"], {
            "A": "previously", "B": "predominantly",
            "C": "practically", "D": "permanently"})


class TestQixuanwuDoc(unittest.TestCase):
    """七选五：短文内嵌空 + A-G 选项池。"""

    DOC = """七选五 Comfort someone who is crying
You should help them 1. _______________ Ask a few questions.
2. _______________ They are sharing a moment.
3. _______________ Give them time.
A. Keep your focus on them.
B. Give some affection if wanted.
C. Let them cry.
D. Crying is not a weakness.
E. Give any help you can.
F. Don't assume you know.
G. You shouldn't feel rushed.
"""

    def test_qixuanwu_blanks_with_pool(self):
        qs = question_parser.split_document(self.DOC)
        blanks = [q for q in qs if q.get("question", "").startswith("第")]
        self.assertEqual(len(blanks), 3)
        self.assertEqual(list(blanks[0]["options"].keys()),
                         ["A", "B", "C", "D", "E", "F", "G"])
        self.assertIn("You should help them", blanks[0].get("context", ""))
