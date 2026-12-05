# -*- coding: utf-8 -*-
"""动词/形容词场景搜的进度窗。"""
import os
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASS = ("(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR "
        "((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))")


def q(sql, args=()):
    con = sqlite3.connect(DB, timeout=20)
    try:
        r = con.execute(sql, args).fetchone()
        return r[0] if r else 0
    finally:
        con.close()


def bar(done, total, width=28):
    if not total:
        return "[" + "-" * width + "]"
    f = int(width * min(done, total) / total)
    return "[" + "#" * f + "-" * (width - f) + "]"


def fmt(sec):
    if sec <= 0 or sec > 86400:
        return "--"
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return ("%d 时 %d 分" % (h, m)) if h else ("%d 分 %d 秒" % (m, s))


TARGET = None
prev = None
prev_t = None
start = time.time()

while True:
    try:
        if TARGET is None:
            TARGET = max(1, q("SELECT COUNT(*) FROM words WHERE deck_id IN (1,2,3) "
                              "AND image_url IS NULL"))
        noimg = q("SELECT COUNT(*) FROM words WHERE deck_id IN (1,2,3) AND (image_url IS NULL OR image_url='')")
        decks = []
        for d, name in ((1, "中考"), (2, "专升本"), (3, "四级")):
            t = q("SELECT COUNT(*) FROM words WHERE deck_id=?", (d,))
            e = q("SELECT COUNT(*) FROM words WHERE deck_id=? AND " + PASS, (d,))
            p = q("SELECT COUNT(*) FROM words WHERE deck_id=? AND image_source IN ('pixabay','pixabay_search')", (d,))
            decks.append((name, e, t, p))
    except Exception as e:
        print("读库失败:", e)
        time.sleep(3)
        continue

    now = time.time()
    speed = 0.0
    if prev is not None and now > prev_t:
        speed = (prev - noimg) / (now - prev_t)
    left = (noimg / speed) if speed > 0.2 else 0
    filled = TARGET - noimg

    os.system("cls")
    print("=" * 62)
    print("        VocaFlash 动词/形容词补图 · 实时进度")
    print("=" * 62)
    print()
    print("  本轮进度    %s" % bar(filled, TARGET))
    print("              %d / %d 词已配图" % (filled, TARGET))
    print()
    print("  速度        %.2f 词/秒" % speed if speed > 0 else "  速度        计算中…")
    print("  预计剩余    %s" % (fmt(left) if left else "--"))
    print("  已运行      %s" % fmt(now - start))
    print()
    print("-" * 62)
    for name, e, t, p in decks:
        print("  %-6s %s %5.1f%%   %d / %d  实拍 %d"
              % (name, bar(e, t, 20), e / t * 100 if t else 0, e, t, p))
    print("-" * 62)
    print("  每秒刷新 · Ctrl+C 退出")
    sys.stdout.flush()

    prev, prev_t = noimg, now
    time.sleep(2)
