# -*- coding: utf-8 -*-
"""按审核结果清理配图：只保留真正对得上词义的图。

判定规则（两轮审核）：
    image_audit=1                                  → 保留（严格初审即通过）
    image_audit=0 且 image_audit2=1                → 保留（宽松复核救回）
    image_audit=0 且 (image_audit2=0 或 NULL)      → 删除
    image_audit IS NULL（未审）                     → 默认删除（宁缺毋滥）

用法：
    python tools/cleanup_word_images.py --dry-run   # 只统计，不动数据
    python tools/cleanup_word_images.py             # 真正清理
"""
import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
IMG_DIR = ROOT / "static" / "wordimg"

KEEP_SQL = "(image_audit=1 OR (image_audit=0 AND image_audit2=1))"
DROP_SQL = "(image_audit IS NOT 1 AND NOT (image_audit=0 AND image_audit2=1))"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row

    total = con.execute(
        "SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''").fetchone()[0]
    keep = con.execute(
        "SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>'' AND "
        + KEEP_SQL).fetchone()[0]
    drop = total - keep

    print("当前有图: %d" % total)
    print("  保留   %d  (%.1f%%)" % (keep, keep / total * 100 if total else 0))
    print("  删除   %d  (%.1f%%)" % (drop, drop / total * 100 if total else 0))
    print()

    # 抽样看看要删的
    samples = con.execute(
        "SELECT word, meaning, image_audit, image_audit2 FROM words "
        "WHERE image_url IS NOT NULL AND image_url<>'' AND " + DROP_SQL +
        " ORDER BY RANDOM() LIMIT 12").fetchall()
    print("待删除样本:")
    for r in samples:
        print("  %-16s audit=%s/%s  %s" % (r["word"], r["image_audit"], r["image_audit2"],
                                           (r["meaning"] or "")[:26]))
    print()

    if args.dry_run:
        print("[dry-run] 未做任何修改")
        con.close()
        return 0

    rows = con.execute(
        "SELECT id, image_url FROM words WHERE image_url IS NOT NULL AND image_url<>'' AND "
        + DROP_SQL).fetchall()

    removed_files = 0
    for r in rows:
        p = IMG_DIR / r["image_url"].rsplit("/", 1)[-1]
        try:
            if p.exists():
                p.unlink()
                removed_files += 1
        except Exception:
            pass
        con.execute(
            "UPDATE words SET image_url=NULL, image_thumb=NULL, image_tags=NULL, "
            "image_query=NULL WHERE id=?", (r["id"],))
    con.commit()

    left = con.execute(
        "SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''").fetchone()[0]
    con.close()
    print("已清理：%d 条记录，删除 %d 个文件" % (len(rows), removed_files))
    print("剩余有图: %d（全部通过审核）" % left)
    return 0


if __name__ == "__main__":
    sys.exit(main())
