# -*- coding: utf-8 -*-
"""写作模板 + 翻译技巧 API 测试 + 真题 section_id 精确定位 + 篇章问答专项测试。"""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.core.practice import PracticeService

DATA = Path(__file__).resolve().parent.parent / "app" / "data"
WT = DATA / "writing_templates.json"
SK = DATA / "translation_skills.json"


def make_client():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    app = create_app(tmp.name)
    client = TestClient(app)
    client.__enter__()
    return client


class TestWTData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = json.loads(WT.read_text(encoding="utf-8"))["templates"]
        cls.skills = json.loads(SK.read_text(encoding="utf-8"))["skills"]

    def test_template_structure(self):
        self.assertGreaterEqual(len(self.templates), 8)
        for t in self.templates:
            self.assertIn("name", t)
            self.assertIn("mnemonic", t)
            self.assertGreaterEqual(len(t["structure"]), 3)  # 三段式
            self.assertGreaterEqual(len(t["phrases"]), 3)
            self.assertGreaterEqual(len(t["practice"]), 2)
            self.assertTrue(t["sample"]["essay"])

    def test_skill_structure(self):
        self.assertGreaterEqual(len(self.skills), 8)
        for s in self.skills:
            self.assertIn("mnemonic", s)
            self.assertGreaterEqual(len(s["points"]), 2)
            self.assertGreaterEqual(len(s["tips"]), 2)


class TestWTApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = make_client()

    def test_templates_list(self):
        d = self.client.get("/api/wt/templates").json()
        self.assertGreaterEqual(len(d["templates"]), 8)

    def test_template_detail(self):
        d = self.client.get("/api/wt/templates/1").json()
        self.assertEqual(d["id"], 1)
        self.assertIn("structure", d)
        self.assertIn("sample", d)

    def test_skills_list_and_detail(self):
        d = self.client.get("/api/wt/skills").json()
        self.assertGreaterEqual(len(d["skills"]), 8)
        s = self.client.get("/api/wt/skills/1").json()
        self.assertIn("points", s)
        self.assertIn("tips", s)

    def test_404(self):
        self.assertEqual(self.client.get("/api/wt/templates/9999").status_code, 404)
        self.assertEqual(self.client.get("/api/wt/skills/9999").status_code, 404)


class TestExamSectionId(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.svc = PracticeService()

    def test_list_exams_has_section_id(self):
        exams = self.svc.list_exams()
        zj = next(e for e in exams if e["source"] == "2023_浙江_新迈")
        sids = [s["section_id"] for s in zj["sections"]]
        self.assertEqual(len(set(sids)), len(sids))  # 唯一
        self.assertEqual(len(zj["sections"]), 7)     # 4阅读 + 七选五 + 选词填空 + 完形

    def test_start_specific_section(self):
        # 2023_浙江_新迈：0-3 阅读4篇 / 4 七选五 / 5 选词填空 / 6 完形填空
        exams = self.svc.list_exams()
        zj = next(e for e in exams if e["source"] == "2023_浙江_新迈")
        self.assertIn("七选五", zj["sections"][4]["title"])
        sess = self.svc.start_exam(zj["source"], section_id=zj["sections"][4]["section_id"])
        self.assertEqual(sess["total"], 5)
        sess5 = self.svc.start_exam(zj["source"], section_id=zj["sections"][5]["section_id"])
        self.assertEqual(sess5["total"], 10)  # 选词填空
        sess7 = self.svc.start_exam(zj["source"], section_id=zj["sections"][6]["section_id"])
        self.assertEqual(sess7["total"], 20)  # 完形填空
        # 第二篇阅读也能练（此前同 type 只能练第一篇）
        sec2 = zj["sections"][1]
        sess2 = self.svc.start_exam(zj["source"], section_id=sec2["section_id"])
        self.assertEqual(sess2["total"], 5)

    def test_saq_exam_exists(self):
        exams = self.svc.list_exams()
        saq = next(e for e in exams if e["source"] == "篇章问答_专项训练")
        self.assertIsNotNone(saq)
        self.assertEqual(len(saq["sections"]), 3)
        for sec in saq["sections"]:
            self.assertEqual(sec["type"], "saq")
            self.assertGreaterEqual(sec["question_count"], 5)
        # 能开练：自评模式
        sess = self.svc.start_exam("篇章问答_专项训练", section_id=saq["sections"][0]["section_id"])
        self.assertEqual(sess["format"], "selfcheck")
        self.assertTrue(sess["passage"])
        self.assertEqual(len(sess["questions"]), 5)

    def test_liu_word_upgrades(self):
        """刘晓燕式单词升级表：可返回并按词搜索。"""
        from app.routers import wt
        d = wt.word_upgrades()
        self.assertGreaterEqual(len(d["upgrades"]), 40)
        q = wt.word_upgrades(q="good")
        self.assertTrue(any("good" in u.get("common", "") for u in q["upgrades"]))

    def test_liu_universal_sentences(self):
        """刘晓燕式万能句型库：含五类位置句型。"""
        from app.routers import wt
        d = wt.universal_sentences()
        self.assertGreaterEqual(len(d["sentences"]), 15)
        cats = {s.get("cat", "") for s in d["sentences"]}
        self.assertIn("开头·引出", cats)
        self.assertIn("结尾·总结", cats)

    def test_liu_long_sentences(self):
        """刘晓燕式长难句：每句都有主干+拆解+考点。"""
        from app.routers import tutorials
        d = tutorials.long_sentences()
        self.assertGreaterEqual(len(d["sentences"]), 10)
        s = d["sentences"][0]
        self.assertIn("stem", s)
        self.assertIn("parts", s)
        self.assertIn("points", s)
        self.assertTrue(s["parts"])

    def test_memory_tools_lookup(self):
        """谐音记忆 + 形近词辨析查询。"""
        from app.core.memory_tools import homophone, confusable
        h = homophone("ambulance")
        self.assertIsNotNone(h)
        self.assertIn("俺不能死", h["phon"])
        c = confusable("affect")
        self.assertTrue(c)
        self.assertIn("effect", c[0]["words"])



    def test_word_forms_lookup(self):
        """单词变形：按任意变形返回整个词族。"""
        from app.core.word_forms import lookup
        fam = lookup("decision")
        self.assertIsNotNone(fam)
        self.assertEqual(fam["base"], "decide")
        forms = {x["form"] for x in fam["forms"]}
        self.assertIn("decision", forms)
        self.assertIn("decisive", forms)
        self.assertIsNone(lookup("notawordxyz"))

    def test_vocab_detail_has_word_forms(self):
        """词库详情接口返回单词变形。"""
        client = make_client()
        r = client.get("/api/vocab/detail?word=happiness")
        client.__exit__(None, None, None)
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertIsNotNone(d.get("word_forms"))
        self.assertEqual(d["word_forms"]["base"], "happy")

    def test_word_forms_coverage_is_comprehensive(self):
        """单词变形库已扩充到 500+ 词族，覆盖专升本必考词性转换。"""
        import json
        from pathlib import Path
        data = json.loads(Path("app/data/word_forms.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["forms"]), 500)
        # 不规则动词过去式/过去分词索引
        from app.core.word_forms import lookup
        self.assertEqual(lookup("drove")["base"], "drive")
        self.assertEqual(lookup("wrote")["base"], "write")
        self.assertEqual(lookup("taught")["base"], "teach")
        # 反义前缀族
        self.assertEqual(lookup("unfair")["base"], "fair")
        self.assertEqual(lookup("impossible")["base"], "possible")
        # heal 词根族
        self.assertEqual(lookup("unhealthy")["base"], "heal")


if __name__ == "__main__":
    unittest.main()

