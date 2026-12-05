# -*- coding: utf-8 -*-
"""用 tags 权重规则重审全部实拍图（纯本地，不调 API）。

规则：搜索词必须落在 tags 前 3 位，或在 tags 里重复出现。
否则视为误配 —— 这类图的画面主体其实不是这个词。

pants 的坠落照就是典型：tags 里 falling 出现 6 次，pants 只出现 1 次且排很后。
"""
import argparse
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def tag_items(tags):
    return [norm(x) for x in (tags or "").split(",") if norm(x)]


def is_primary(tags, word):
    """这个词是不是 tags 里的主要标签。"""
    w = norm(word)
    if not w:
        return False
    items = tag_items(tags)
    hits = 0
    first = None
    for i, it in enumerate(items):
        if it == w or it.startswith(w) or w.startswith(it):
            hits += 1
            if first is None:
                first = i
    if hits == 0:
        return False
    return hits >= 2 or (first is not None and first < 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="真的清图（默认只统计）")
    ap.add_argument("--min-tags", type=int, default=3,
                    help="tags 少于这个数就不判（信息不足）")
    args = ap.parse_args()

    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, word, meaning, image_url, image_tags, image_source, deck_id, image_manual "
        "FROM words WHERE image_url IS NOT NULL AND image_url<>'' "
        "AND image_source IN ('pixabay','pixabay_search')").fetchall()

    bad = []
    no_tags = 0
    ok = 0
    for r in rows:
        tags = r["image_tags"] or ""
        if len(tag_items(tags)) < args.min_tags:
            no_tags += 1
            continue
        if is_primary(tags, r["word"]):
            ok += 1
        else:
            bad.append(r)

    print("实拍总数: %d" % len(rows))
    print("  通过（词是主要标签）: %d" % ok)
    print("  tags 信息不足跳过:    %d" % no_tags)
    print("  判定为误配:           %d" % len(bad))
    if rows:
        print("  误配率: %.1f%%" % (len(bad) / max(1, len(rows) - no_tags) * 100))

    print("\n误配示例（前 25 个）:")
    for r in bad[:25]:
        items = tag_items(r["image_tags"])
        print("  %-14s tags[:4]=%s" % (r["word"], items[:4]))

    if not args.apply:
        print("\n[dry] 未修改。加 --apply 清图。")
        con.close()
        return 0

    for r in bad:
        p = ROOT / "static" / "wordimg" / (r["image_url"] or "").rsplit("/", 1)[-1]
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass
        con.execute("""UPDATE words SET image_url=NULL, image_thumb=NULL, image_tags=NULL,
            image_prompt=NULL, image_source=NULL,
            image_audit=NULL, image_audit2=NULL, image_audit3=NULL, image_manual=NULL
            WHERE id=?""", (r["id"],))
    con.commit()
    con.close()
    print("\n已清图 %d 张，待补词卡/重搜" % len(bad))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
