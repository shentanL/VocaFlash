# -*- coding: utf-8 -*-
"""回填图像智能元数据：分类/资格、尺寸、sha256、phash、许可、缺文件检测。

只做 additive 更新，不删除任何图片；默认只预览，--apply 才写库。
用法：python tools/backfill_image_intelligence.py [--apply] [--limit N]
"""
import argparse
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.db import VocabDB  # noqa: E402
from app.core import image_intelligence as ii  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    db = VocabDB(str(ROOT / "vocabflash.db"))

    c = ii.classify_all(db, apply=args.apply)
    print("分类:", c["eligibility"])

    rows = db._query(
        "SELECT id, word, image_url, image_source, image_status FROM words"
        " WHERE COALESCE(image_url,'')<>''")
    if args.limit:
        rows = rows[:args.limit]
    hashes = defaultdict(list)
    phash = defaultdict(list)
    missing = 0
    updated = 0
    t0 = time.time()
    for wid, word, rel, src, status in rows:
        name = (rel or "").rsplit("/", 1)[-1]
        p = ROOT / "static" / "wordimg" / name
        if not p.exists():
            missing += 1
            if args.apply:
                db._execute("UPDATE words SET image_status='needs_replacement' WHERE id=?", (wid,))
            continue
        meta = ii.file_metadata(p)
        hashes[meta["sha256"]].append((wid, word, rel))
        if meta["phash"]:
            phash[meta["phash"]].append((wid, word))
        if args.apply:
            db._execute(
                "UPDATE words SET image_width=?, image_height=?, image_sha256=?,"
                " image_phash=?, image_license=CASE WHEN COALESCE(image_license,'')=''"
                " THEN ? ELSE image_license END,"
                " image_reviewed_at=COALESCE(NULLIF(image_reviewed_at,''), datetime('now','localtime'))"
                " WHERE id=?",
                (meta["width"], meta["height"], meta["sha256"], meta["phash"],
                 ii.license_for_source(src), wid))
            updated += 1
    if args.apply:
        db._commit()
        # 许可未确认的 wikimedia 不进正常卡片（人工复核后再放行）
        db._execute("UPDATE words SET image_status='pending_review'"
                    " WHERE image_source='wikimedia' AND image_status='approved'")
        db._commit()
    dup_sha = [(h, v) for h, v in hashes.items() if len(v) > 1]
    dup_ph = [(h, v) for h, v in phash.items() if len(v) > 1]
    print("图片:", len(rows), "已更新:", updated, "缺文件:", missing,
          "精确重复组:", len(dup_sha), "感知重复组:", len(dup_ph),
          "耗时 %.1fs" % (time.time() - t0))
    if dup_sha:
        print("精确重复示例:", dup_sha[0][1][:3])
    if dup_ph:
        print("感知重复示例:", dup_ph[0][1][:3])
    db.close()


if __name__ == "__main__":
    main()
