# -*- coding: utf-8 -*-
"""数据库 + 词库模块测试（SQLite 用临时文件，跑完即删）。"""
import json
import tempfile
import unittest
from pathlib import Path

from app.db import VocabDB
from app import vocab


class TestVocabLoading(unittest.TestCase):
    """三档内置词库 JSON 的完整性与格式"""

    def test_three_levels_exist(self):
        for level in ("zhongkao", "zhuanshengben", "cet4"):
            path = Path(__file__).parent.parent / "app" / "data" / f"vocab_{level}.json"
            self.assertTrue(path.exists(), f"缺少词库 {level}")
            items = json.loads(path.read_text(encoding="utf-8"))
            self.assertGreater(len(items), 1000, f"{level} 词数过少: {len(items)}")

    def test_vocab_entry_fields(self):
        items = vocab.load_level("zhongkao")
        first = items[0]
        for field in ("word", "phonetic", "meaning", "example", "example_cn"):
            self.assertIn(field, first)
        self.assertTrue(first["word"].isalpha())

    def test_vocab_counts(self):
        # 与构建脚本输出一致（真实数据核对：考纲并集）
        self.assertEqual(len(vocab.load_level("zhongkao")), 2394)
        self.assertEqual(len(vocab.load_level("zhuanshengben")), 4229)
        self.assertEqual(len(vocab.load_level("cet4")), 5186)


class TestVocabDB(unittest.TestCase):
    """SQLite 词库导入 + 查询（临时库，不污染生产数据）"""

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = VocabDB(self.tmp.name)

    def tearDown(self):
        self.db.close()
        try:
            Path(self.tmp.name).unlink()
        except OSError:
            pass

    def test_import_is_idempotent(self):
        self.db.import_all_levels()
        count1 = self.db.word_count("cet4")
        self.db.import_all_levels()  # 重复导入不产生重复
        count2 = self.db.word_count("cet4")
        self.assertEqual(count1, count2)

    def test_deck_list_three_levels(self):
        self.db.import_all_levels()
        decks = self.db.list_decks()
        keys = {d["key"] for d in decks}
        self.assertEqual(keys, {"zhongkao", "zhuanshengben", "cet4"})

    def test_deck_word_counts_match_data(self):
        self.db.import_all_levels()
        expected = {
            "zhongkao": 2394,
            "zhuanshengben": 4229,
            "cet4": 5186,
        }
        for d in self.db.list_decks():
            self.assertEqual(d["total_words"], expected[d["key"]], d["key"])

    def test_query_words_pagination(self):
        self.db.import_all_levels()
        page1 = self.db.query_words("cet4", limit=20, offset=0)
        self.assertEqual(len(page1), 20)
        page2 = self.db.query_words("cet4", limit=20, offset=20)
        self.assertNotEqual([w["word"] for w in page1],
                            [w["word"] for w in page2])

    def test_search_word(self):
        self.db.import_all_levels()
        # ability 属基础层（中考词表也有）已被屏蔽；改用核心层词 abandon
        hits = self.db.search_words("zhuanshengben", "abandon")
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0]["word"], "abandon")

    def test_search_chinese_meaning(self):
        self.db.import_all_levels()
        hits = self.db.search_words("cet4", "突然")
        self.assertGreaterEqual(len(hits), 1)

    def test_search_wildcards_are_literal(self):
        """B1：% 和 _ 不能当通配符返回全库。"""
        self.db.import_all_levels()
        self.assertEqual(self.db.search_words_page("zhuanshengben", "%")[1], 0)
        self.assertEqual(self.db.search_words_page("zhuanshengben", "_")[1], 0)

    def test_search_ranking_and_pagination(self):
        """B2/B3：exact/prefix 优先；去重后总数为真实 distinct 数，分页可翻。"""
        self.db.import_all_levels()
        page, total = self.db.search_words_page("zhuanshengben", "a", limit=5)
        self.assertNotIn("AD", [w["word"] for w in page])
        self.assertGreaterEqual(total, 1)
        w1, n1 = self.db.search_words_page("zhuanshengben", "an", limit=30)
        w2, n2 = self.db.search_words_page("zhuanshengben", "an", limit=30, offset=30)
        self.assertEqual(n1, n2)
        self.assertGreater(n1, 60)
        self.assertEqual(len(w1), 30)
        self.assertEqual(len(w2), 30)
        self.assertNotEqual({x["word"] for x in w1}, {x["word"] for x in w2})

    def test_search_resolves_inflection_and_hyphen(self):
        """B4：studies→study；e mail→e-mail。"""
        self.db.import_all_levels()
        self.assertEqual(self.db.search_words_page("zhuanshengben", "studies")[0][0]["word"], "study")
        self.assertEqual(self.db.search_words_page("zhuanshengben", "e mail")[0][0]["word"], "e-mail")

    def test_word_detail_includes_fields(self):
        self.db.import_all_levels()
        w = self.db.query_words("zhuanshengben", limit=1)[0]
        for field in ("id", "word", "phonetic", "meaning", "example", "example_cn"):
            self.assertIn(field, w)


if __name__ == "__main__":
    unittest.main()
