# -*- coding: utf-8 -*-
"""最终图像集合校验（确定性、可重复、无外部调用）：写状态/原因/许可/版本 + 重复报告。"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.db import VocabDB  # noqa: E402
from app.core import image_intelligence as ii  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    db = VocabDB(str(ROOT / "vocabflash.db"))
    res = ii.finalize_collection(db, apply=args.apply)
    print("finalize", res)
    rows = db._query(
        "SELECT id, word, image_url, image_sha256, image_phash, image_status"
        " FROM words WHERE COALESCE(image_url,'')<>''")
    by_sha = defaultdict(list)
    by_ph = defaultdict(list)
    for wid, word, url, sha, ph, st in rows:
        if sha:
            by_sha[sha].append({"word_id": wid, "word": word, "image_url": url, "status": st})
        if ph:
            by_ph[ph].append({"word_id": wid, "word": word, "image_url": url, "status": st})
    exact = [v for v in by_sha.values() if len(v) > 1]
    near = [v for v in by_ph.values() if len(v) > 1]
    report = {
        "validation_version": ii.VALIDATION_VERSION,
        "total_image_records": len(rows),
        "exact_duplicate_groups": len(exact),
        "perceptual_duplicate_groups": len(near),
        "policy": "No files deleted. Exact duplicates are reported for reversible canonical reuse; "
                  "perceptual matches are not merged automatically. All original associations kept.",
        "exact_groups_sample": exact[:50],
        "perceptual_groups_sample": near[:50],
    }
    out = ROOT / "app" / "data" / "image_duplicate_report.json"
    if args.apply:
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        db._commit()
    print("duplicates", len(exact), len(near), "report", out if args.apply else "(dry-run)")
    db.close()


if __name__ == "__main__":
    main()
