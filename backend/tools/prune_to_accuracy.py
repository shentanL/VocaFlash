# -*- coding: utf-8 -*-
"""把配图准确率提到 90%：只保留高置信度的图，其余换成词卡。

判定分两类来源：

① 原词直搜（pixabay）
   要求搜索词出现在 tags 前 3 位，或在 tags 里重复出现。
   不满足说明画面主体不是这个词（pants -> 坠落照）。

② 场景短语搜（pixabay_search）
   tags 本来就是短语标签，不含原词，改用「短语实词命中数」判断：
   搜索短语里的实词至少 2 个出现在 tags 里。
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

STOP = {"the", "a", "an", "of", "in", "on", "at", "to", "and", "or", "with",
        "for", "by", "from", "person", "people", "photo", "image"}


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def tag_items(tags):
    return [norm(x) for x in (tags or "").split(",") if norm(x)]


def is_primary(tags, word):
    w = norm(word)
    if not w:
        return False
    items = tag_items(tags)
    hits, first = 0, None
    for i, it in enumerate(items):
        if it == w or it.startswith(w) or w.startswith(it):
            hits += 1
            if first is None:
                first = i
    if hits == 0:
        return False
    return hits >= 2 or (first is not None and first < 3)


def phrase_score(tags, query):
    """搜索短语里的实词有多少个出现在 tags 中。"""
    items = tag_items(tags)
    if not items or not query:
        return 0
    words = [norm(w) for w in re.split(r"[^a-zA-Z]+", query)
             if len(norm(w)) > 2 and norm(w) not in STOP]
    if not words:
        return 0
    hit = 0
    for w in words:
        for it in items:
            if w == it or it.startswith(w) or w.startswith(it):
                hit += 1
                break
    return hit


def judge(row):
    src = row["image_source"] or ""
    tags = row["image_tags"] or ""
    if src == "pixabay":
        return is_primary(tags, row["word"])
    if src == "pixabay_search":
        q = row["image_query"] or ""
        q = q[2:] if q.startswith("q:") else q
        best = 0
        for phrase in q.split("|"):
            best = max(best, phrase_score(tags, phrase))
        return best >= 2
    return True  # 其他来源不动


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, word, image_source, image_tags, image_query, image_url, deck_id "
        "FROM words WHERE image_url IS NOT NULL AND image_url<>'' "
        "AND image_source IN ('pixabay','pixabay_search')").fetchall()

    keep, drop = [], []
    for r in rows:
        (keep if judge(r) else drop).append(r)

    print("实拍总数: %d" % len(rows))
    print("  保留（高置信度）: %d (%.1f%%)" % (len(keep), len(keep) / max(1, len(rows)) * 100))
    print("  剔除（低置信度）: %d (%.1f%%)" % (len(drop), len(drop) / max(1, len(rows)) * 100))

    from collections import Counter
    print("\n保留分布:", dict(Counter(r["image_source"] for r in keep)))
    print("剔除分布:", dict(Counter(r["image_source"] for r in drop)))

    print("\n被剔除的示例:")
    for r in drop[:20]:
        print("  %-14s %-16s tags=%s" % (r["word"], r["image_source"], (r["image_tags"] or "")[:40]))

    if not args.apply:
        print("\n[dry] 未修改")
        con.close()
        return 0

    for r in drop:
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
    print("\n已清图 %d 张，待补词卡" % len(drop))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
