# -*- coding: utf-8 -*-
"""音素模块测试：44 音素表完整性 + 音标拆分器。"""
import unittest

from app.core.phonetics import list_phonemes, parse_phonetic, phoneme_info


class TestPhonemeTable(unittest.TestCase):
    def test_44_standard_phonemes(self):
        d = list_phonemes()
        self.assertEqual(d["total"], 44)
        self.assertEqual(d["vowel_count"], 20)      # 12 单元音 + 8 双元音
        self.assertEqual(d["consonant_count"], 24)

    def test_every_phoneme_has_example_word(self):
        d = list_phonemes()
        for ph in d["vowels"] + d["consonants"]:
            self.assertTrue(ph["word"], f"{ph['ipa']} 缺例词")
            self.assertTrue(ph["phon"], f"{ph['ipa']} 缺例词音标")
            self.assertTrue(ph["type"], f"{ph['ipa']} 缺分类")

    def test_vowel_consonant_partition(self):
        d = list_phonemes()
        vowel_ips = {p["ipa"] for p in d["vowels"]}
        cons_ips = {p["ipa"] for p in d["consonants"]}
        self.assertEqual(len(vowel_ips & cons_ips), 0)
        self.assertIn("iː", vowel_ips)
        self.assertIn("tʃ", cons_ips)

    def test_diphthongs_are_vowels(self):
        d = list_phonemes()
        diph = [p for p in d["vowels"] if p["type"] == "双元音"]
        self.assertEqual(len(diph), 8)  # eɪ aɪ ɔɪ aʊ əʊ ɪə eə ʊə

    def test_phoneme_info_lookup(self):
        info = phoneme_info("æ")
        self.assertEqual(info["word"], "cat")
        self.assertIsNone(phoneme_info("zz"))  # 非法音素


class TestPhoneticParser(unittest.TestCase):
    def test_parse_ability(self):
        self.assertEqual(parse_phonetic("əˈbɪlɪtɪ"),
                         ["ə", "b", "ɪ", "l", "ɪ", "t", "ɪ"])

    def test_parse_stress_variants(self):
        # 撇号重音（KyleBing 数据风格）
        self.assertEqual(parse_phonetic("ə'bɪlɪtɪ"),
                         ["ə", "b", "ɪ", "l", "ɪ", "t", "ɪ"])
        # IPA 重音符号
        self.assertEqual(parse_phonetic("ˈæbəndən"),
                         ["æ", "b", "ə", "n", "d", "ə", "n"])

    def test_parse_long_vowel_ascii_colon(self):
        self.assertEqual(parse_phonetic("si:"), ["s", "iː"])
        self.assertEqual(parse_phonetic("siː"), ["s", "iː"])

    def test_parse_diphthong_and_affricate(self):
        self.assertEqual(parse_phonetic("tʃɪn"), ["tʃ", "ɪ", "n"])
        self.assertEqual(parse_phonetic("naʊ"), ["n", "aʊ"])

    def test_parse_empty(self):
        self.assertEqual(parse_phonetic(""), [])
        self.assertEqual(parse_phonetic(None), [])

    def test_all_parsed_phonemes_known(self):
        """词库音标拆出的音素必须都在 44 音素表内（保证可发音）。"""
        import json
        from pathlib import Path
        known = {p["ipa"] for p in list_phonemes()["vowels"] + list_phonemes()["consonants"]}
        data_dir = Path(__file__).parent.parent / "app" / "data"
        unknown = set()
        for fn in ("vocab_zhongkao.json", "vocab_zhuanshengben.json", "vocab_cet4.json"):
            items = json.loads((data_dir / fn).read_text(encoding="utf-8"))
            for item in items[:500]:  # 每档抽样 500 词验证
                for ph in parse_phonetic(item.get("phonetic", "")):
                    if ph not in known:
                        unknown.add(ph)
        self.assertEqual(unknown, set(), f"音标含未知音素: {unknown}")

if __name__ == "__main__":
    unittest.main()

if __name__ == "__main__":
    unittest.main()
