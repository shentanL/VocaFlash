# -*- coding: utf-8 -*-
"""V2.2 生词提取管线回归测试（移植自 WORD-EXTRACTION-SOLUTION §7）。"""
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from app.db import VocabDB
from app.core import word_tools as wt
from app.core import word_pipeline as wp


def make_db():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db = VocabDB(tmp.name)
    db.import_all_levels()
    return db, tmp.name


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.db, self.path = make_db()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        try:
            self.db.close()
            Path(self.path).unlink()
        except OSError:
            pass

    def learn(self, word):
        info = self.db.word_lookup(word)
        self.assertIsNotNone(info, word)
        self.db.upsert_review_state(info["word_id"], 3, 5, 2.5, "2099-01-01", 2, 0, 0)

    def run_extract(self, texts, limit=30):
        return wt.extract_unknown_full(self.db, texts, limit=limit)

    def words(self, text, limit=30):
        return [w["word"] for w in self.run_extract([text], limit=limit)["words"]]

    # ---- Bug 1: 已学词必须用 canonical lemma 过滤
    def test_learned_lemma_hides_inflected_forms(self):
        self.learn("study")
        for form in ("studies", "studied", "studying"):
            found = self.words(f"She {form} hard.")
            self.assertNotIn("study", found)
            self.assertNotIn(form, found)

    def test_irregular_forms_hidden(self):
        self.learn("run")
        found = self.words("He ran and runs.")
        self.assertFalse({"run", "ran", "runs"} & set(found))

    def test_learned_note_other_case(self):
        self.db.collect_word("zzzzquux")
        found = self.words("Zzzzquux. The zzzzquux.")
        self.assertNotIn("zzzzquux", found)

    def test_wrong_derivational_lemma_not_emitted(self):
        self.assertNotIn("student", self.words("She studies hard."))

    def test_library_headword_keeps_own_state(self):
        self.learn("run")
        self.assertIn("running", self.words("Running is fun."))

    # ---- Bug 2: 屈折聚合
    def test_inflections_share_one_entry(self):
        r = self.run_extract(["She runs. He ran."])
        runs = [w for w in r["words"] if w["word"] == "run"]
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["count"], 2)
        self.assertEqual(set(runs[0]["forms"]), {"runs", "ran"})

    def test_no_duplicate_lemmas(self):
        ws = self.words("The boxes and a box. Wolves, a wolf. Children, a child.")
        self.assertEqual(len(ws), len(set(ws)))

    # ---- Bug 3: 分词
    def test_possessive_not_dropped(self):
        self.assertIn("cat", self.words("The cat's toy was big. Cat's food.", 50))

    def test_hyphen_library_entry_extractable(self):
        self.assertIn("e-mail", self.words("Send an e-mail now.", 50))

    def test_compound_parts_not_lost(self):
        self.assertTrue(any(w.startswith("zorb") for w in self.words("A zorbing-flangeish tuxedo.", 50)))

    def test_curly_apostrophe(self):
        self.assertIn("cat", self.words("The cat\u2019s toy. The cat\u2019s bed.", 50))

    def test_proper_noun_not_candidate(self):
        self.assertNotIn("zhangwei", self.words("Then Mr Zhangwei left.", 50))

    def test_abbreviation_not_candidate(self):
        self.assertNotIn("ghqx", self.words("The GHQX said so.", 50))

    def test_no_silent_drop_accounting(self):
        skipped = self.run_extract(["Don't stop. NASA and Zhangwei."])["skipped"]
        self.assertGreaterEqual(sum(skipped.values()), 3)

    # ---- Bug 4: 截断与确定性
    def test_limit_applied_after_filtering(self):
        import json
        lib = [e["word"] for e in json.load(open(Path(__file__).parent.parent / "app/data/vocab_cet4.json", encoding="utf-8"))
               if e["word"].isalpha() and e["word"].islower() and len(e["word"]) >= 3
               and e["word"] not in wt.STOPWORDS][:240]
        for w in lib:
            self.learn(w)
        text = " ".join((w + " ") * 3 for w in lib) + " zorb quibble flange wombat tuxedo"
        found = set(self.words(text, 30))
        self.assertTrue({"zorb", "quibble", "flange", "wombat", "tuxedo"} <= found)

    def test_deterministic_ranking(self):
        text = "zorb quibble flange wombat tuxedo zorb"
        a = self.words(text)
        b = self.words(text)
        self.assertEqual(a, b)
        self.assertEqual(a[0], "zorb")

    def test_truncation_is_reported(self):
        t = " ".join(a + b for a in ("zq", "xv", "wk") for b in ("lm", "nr", "ts", "pd", "cf", "gh", "jb"))
        r = self.run_extract([t], 5)
        self.assertTrue(r["truncated"])
        self.assertGreaterEqual(r["total_candidates"], 5)

    # ---- Bug 5: 不再做未验证词干
    def test_no_unverified_transformations(self):
        lex = {w for (w,) in self.db._query("SELECT LOWER(word) FROM words")}
        rs = wp.Resolver(lex)
        for form in ("running", "studies", "tried", "making", "boxes", "zorbs", "ran"):
            r = rs.resolve(form)
            self.assertTrue(r.lemma in lex or r.lemma == form)

    def test_survives_word_family_failure(self):
        with mock.patch("app.core.word_forms._load", side_effect=RuntimeError("corrupt")):
            self.assertIn("hard", self.words("She studied hard.", 50))

    # ---- Bug 6: 客户端不再限 30 条
    def test_client_does_not_cap_at_30(self):
        p = Path(__file__).parent.parent / "frontend/assets/practice.js"
        self.assertNotIn("texts.slice(0, 30)", p.read_text(encoding="utf-8"))

    # ---- 写路径：答错自动收集不得改动已学词
    def test_collect_question_words_does_not_touch_known(self):
        self.learn("run")
        wid = self.db.word_lookup("run")["word_id"]
        wt.collect_question_words(self.db, "He runs fast.", {}, "x")
        collected = self.db._query("SELECT collected FROM review_state WHERE word_id=?", (wid,))
        self.assertEqual(collected, [(0,)])

    # ---- 安全 / 兼容
    def test_extraction_read_only(self):
        self.learn("study")
        self.db.collect_word("zzzzquux")
        before = [self.db._query(q) for q in (
            "SELECT * FROM review_state ORDER BY word_id",
            "SELECT id,word FROM words ORDER BY id",
            "SELECT * FROM vocab_notes ORDER BY id")]
        self.run_extract(["She studies. Zorb. Zzzzquux."])
        after = [self.db._query(q) for q in (
            "SELECT * FROM review_state ORDER BY word_id",
            "SELECT id,word FROM words ORDER BY id",
            "SELECT * FROM vocab_notes ORDER BY id")]
        self.assertEqual(before, after)

    def test_malformed_input(self):
        for bad in ([], [""], [None, 5, {}], ["\x00\u200b"], ["   "], None):
            self.assertIsInstance(self.run_extract(bad)["words"], list)

    def test_learned_state_unreadable_fails_closed(self):
        with mock.patch.object(VocabDB, "_query", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                wp.extract(self.db, ["She studies."])

    def test_response_shape_compatible(self):
        words = wt.extract_unknown(self.db, ["The zorb appeared."], limit=5)
        for rec in words:
            self.assertIn("word", rec)
            self.assertIn("count", rec)
            self.assertIn("in_library", rec)
            self.assertIn("meaning", rec)
            self.assertIn("phonetic", rec)

    def test_perf_200k_tokens(self):
        import random
        random.seed(1)
        vocab = [w for (w,) in self.db._query("SELECT LOWER(word) FROM words LIMIT 5000")]
        text = " ".join(random.choice(vocab) for _ in range(200_000))
        t0 = time.time()
        self.run_extract([text], 40)
        self.assertLess(time.time() - t0, 10.0)

    # ---- 验收指标
    def test_A1_no_known_word_false_positives(self):
        import random
        random.seed(7)
        pool = [w for (w,) in self.db._query(
            "SELECT LOWER(word) FROM words WHERE LENGTH(word)>=3 ORDER BY id LIMIT 2000")]
        sample = random.sample(pool, 200)
        for w in sample:
            self.learn(w)
        text = " ".join(sample)
        found = set(self.words(text, 200))
        self.assertFalse(found & set(sample))

    def test_A3_count_equals_form_sum(self):
        r = self.run_extract(["She runs. He ran. They are running."])
        for rec in r["words"]:
            self.assertEqual(rec["count"], sum(rec["forms"].values()))

    def test_A9_learned_across_decks_is_global(self):
        info = self.db.word_lookup("study")
        self.learn("study")
        text = "She studies hard."
        self.assertNotIn("study", self.words(text))
        self.assertFalse([w for w in self.words(text) if w == "studies"])

    def test_api_extract_shape_and_bounds(self):
        from fastapi.testclient import TestClient
        from app.main import create_app
        app = create_app(self.path)
        with TestClient(app) as client:
            r = client.post("/api/words/extract", json={"texts": ["The zorblax appeared."]})
            self.assertEqual(r.status_code, 200)
            d = r.json()
            for key in ("total", "words", "total_candidates", "truncated", "truncated_input", "skipped"):
                self.assertIn(key, d)
            self.assertTrue(any(w["word"] == "zorblax" for w in d["words"]))
            bad = client.post("/api/words/extract", json={"texts": ["x"] * 5001})
            self.assertEqual(bad.status_code, 422)

    def test_A4_token_accounting(self):
        text = "The cat's e-mail was well-known. Don't stop. NASA came."
        whole = set()
        lex = {w for (w,) in self.db._query("SELECT LOWER(word) FROM words")}
        toks = wp.tokenize(text, whole_lib=frozenset(k for k in lex if "-" in k or "'" in k))
        r = self.run_extract([text], 1000)
        self.assertEqual(sum(r["skipped"].values()) + sum(w["count"] for w in r["words"]), len(toks))

    def test_A6_ranking_is_hashseed_independent(self):
        import json, os, subprocess, sys
        script = (
            "import json,sys;"
            "from app.db import VocabDB;"
            "from app.core.word_tools import extract_unknown;"
            f"db=VocabDB({self.path!r});"
            "print(json.dumps([w['word'] for w in extract_unknown(db,['zorb quibble flange wombat tuxedo zorb'],limit=20)]))"
        )
        outs = []
        for seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            p = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                               cwd=str(Path(__file__).parent.parent), env=env, timeout=120)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            outs.append(json.loads(p.stdout.strip().splitlines()[-1]))
        self.assertEqual(outs[0], outs[1])

    def test_translate_uses_canonical_lemma(self):
        from app.core import translate
        got = translate._extract_words(self.db, "She studies hard every day.")
        self.assertIn("study", got)
        self.assertNotIn("studies", got)

    def test_legacy_kill_switch_restores_old_path(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"VOCAFLASH_LEGACY_EXTRACT": "1"}):
            found = self.words("She studies hard.")
        self.assertIn("student", found)


if __name__ == "__main__":
    unittest.main()
