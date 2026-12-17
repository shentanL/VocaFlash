# -*- coding: utf-8 -*-
"""词语图像智能（2026-12）单元测试：分类/资格/查询/提示词/排序/元数据。"""
import unittest
from pathlib import Path
import tempfile

from app.core import image_intelligence as ii


class TestImageIntelligence(unittest.TestCase):
    def test_classification_taxonomy(self):
        self.assertEqual(ii.classify_word("apple", "n. 苹果")["eligibility"], "high_visual_value")
        self.assertEqual(ii.classify_word("teacher", "n. 教师")["category"], "people_role")
        self.assertEqual(ii.classify_word("jump", "v. 跳")["category"], "action")
        self.assertEqual(ii.classify_word("although", "conj. 虽然")["eligibility"],
                         "not_suitable_for_imaging")
        self.assertEqual(ii.classify_word("above", "prep. 在……上面")["category"],
                         "spatial_relation")
        self.assertEqual(ii.classify_word("make up for", "v. 弥补")["category"], "idiom")
        self.assertEqual(ii.classify_word("justice", "n. 正义")["eligibility"],
                         "low_visual_value")

    def test_search_queries_are_sense_aware_not_bare_word(self):
        qs = ii.build_search_queries("bank", "n. 银行", "concrete_noun")
        self.assertTrue(qs)
        self.assertTrue(all(q.strip().lower() != "bank" for q in qs))
        self.assertTrue(any("bank" in q.lower() for q in qs))
        self.assertTrue(any("clerc" in q.lower() or "object" in q.lower() or "photo" in q.lower()
                            for q in qs))

    def test_generation_prompt_forbids_text(self):
        p = ii.generation_prompt("bank", "n. 银行", "concrete_noun").lower()
        self.assertIn("no text", p)
        self.assertIn("no watermark", p)
        self.assertIn("no letters", p)
        self.assertIn("银行", p)

    def test_candidate_ranking(self):
        cands = [
            {"id": 1, "tags": "nature, sky", "source": "pixabay", "width": 800, "height": 600},
            {"id": 2, "tags": "apple, fruit, red", "source": "pixabay", "width": 800, "height": 600},
            {"id": 3, "tags": "apple", "source": "ai", "width": 200, "height": 200},
        ]
        out = ii.rank_candidates("apple", "n. 苹果", cands)
        self.assertEqual(out[0]["id"], 2)
        self.assertGreater(out[0]["score"], out[-1]["score"])

    def test_finalize_record_rules(self):
        base = {"image_url": "/wordimg/x.jpg", "image_source": "pixabay_search",
                "image_manual": None, "image_audit": 1, "image_audit2": None,
                "image_audit3": None, "image_category": "concrete_noun",
                "image_eligibility": "high_visual_value", "image_width": 800,
                "image_height": 600, "image_sha256": "a" * 64}
        self.assertEqual(ii.finalize_record(base)["status"], "approved")
        self.assertEqual(ii.finalize_record({**base, "image_manual": 0})["status"], "rejected")
        self.assertEqual(ii.finalize_record({**base, "image_eligibility": "not_suitable_for_imaging"})["status"], "rejected")
        self.assertEqual(ii.finalize_record({**base, "image_width": 100, "image_height": 80})["status"], "needs_replacement")
        self.assertEqual(ii.finalize_record({**base, "image_sha256": ""})["status"], "needs_replacement")
        self.assertEqual(ii.finalize_record({**base, "image_source": "ai"})["status"], "pending_review")
        self.assertEqual(ii.finalize_record({**base, "image_audit": 0, "image_audit2": None,
                                             "image_audit3": 1})["status"], "pending_review")
        self.assertEqual(ii.finalize_record({**base, "image_manual": 1, "image_source": "pixabay"})["status"], "approved")

    def test_ai_license_not_claimed_project_owned(self):
        self.assertNotIn("project-owned", ii.license_for_source("ai").lower())

    def test_license_mapping(self):
        self.assertEqual(ii.license_for_source("pixabay_search"), "Pixabay Content License")
        self.assertIn("CogView", ii.license_for_source("ai"))
        self.assertIn("verif", ii.license_for_source("wikimedia").lower())
        self.assertEqual(ii.license_for_source("unknown"), "")

    def test_file_metadata(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.png"
            Image.new("RGB", (32, 24), "white").save(p)
            m = ii.file_metadata(p)
            self.assertEqual((m["width"], m["height"]), (32, 24))
            self.assertEqual(len(m["sha256"]), 64)
            self.assertTrue(m["phash"])


if __name__ == "__main__":
    unittest.main()
