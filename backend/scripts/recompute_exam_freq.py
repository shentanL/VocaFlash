# -*- coding: utf-8 -*-
"""一次性按 canonical lemma 重算真题考频（V2.2，数据派生量，可重复执行）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.db import VocabDB
from app.core.word_tools import exam_freq_map


def main(db_path: str) -> int:
    db = VocabDB(db_path)
    fm = exam_freq_map(db)
    db.set_exam_freqs(fm, reset=True)
    rows = db._query("SELECT COUNT(*), SUM(exam_freq) FROM words WHERE exam_freq>0")
    print(f"lemmas={len(fm)} words_with_freq={rows[0][0]} total_hits={rows[0][1]}")
    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "vocabflash.db"))
