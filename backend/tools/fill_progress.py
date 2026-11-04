# -*- coding: utf-8 -*-
"""全库补图进度 — 中考 / 专升本 / 四级 三库一起看。"""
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

PASS = "(image_audit=1 OR (image_audit=0 AND image_audit2=1) OR image_manual=1 OR image_audit3=1)"


def q(sql, args=()):
    con = sqlite3.connect(DB, timeout=20)
    try:
        r = con.execute(sql, args).fetchone()
        return r[0] if r else 0
    finally:
        con.close()


def bar(done, total, width=30):
    if not total:
        return "[" + "-" * width + "]"
    f = int(width * min(done, total) / total)
    return "[" + "#" * f + "-" * (width - f) + "]"


def fmt(sec):
    if sec <= 0 or sec > 86400:
        return "--"
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    return ("%d 小时 %d 分" % (h, m)) if h else ("%d 分 %d 秒" % (m, s))


TARGET = None          # 本窗口启动时的待搜数量
prev = None
prev_t = None
start = time.time()
stall = None

while True:
    try:
        if TARGET is None:
            TARGET = q("SELECT COUNT(*) FROM words WHERE deck_id IN (1,3) AND "
                       "COALESCE(" + PASS + ", 0) = 0 AND image_url IS NULL")
            TARGET = max(TARGET, 1)
        searched = q("SELECT COUNT(*) FROM words WHERE deck_id IN (1,3) "
                     "AND image_query LIKE 'q:%'")
        total_all = q("SELECT COUNT(*) FROM words")
        pass_all = q("SELECT COUNT(*) FROM words WHERE " + PASS)
        decks = []
        for d, name in ((1, "中考"), (2, "专升本"), (3, "四级")):
            t = q("SELECT COUNT(*) FROM words WHERE deck_id=?", (d,))
            e = q("SELECT COUNT(*) FROM words WHERE deck_id=? AND " + PASS, (d,))
            decks.append((name, e, t))
        withimg = q("SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''")
    except Exception as e:
        print("读库失败:", e)
        time.sleep(3)
        continue

    now = time.time()
    speed = 0.0
    if prev is not None and now > prev_t:
        speed = (searched - prev) / (now - prev_t)
    left = (TARGET - searched) / speed if speed > 0.3 else 0

    if prev is not None and searched == prev:
        if stall is None:
            stall = now
    else:
        stall = None
    done = stall is not None and (now - stall) > 90

    os.system("cls")
    print("=" * 64)
    print("          VocaFlash 全库补图 · 实时进度")
    print("=" * 64)
    print()
    print("  场景搜索    %s" % bar(searched, TARGET))
    print("              目标 %d 个待补词（中考+四级 名/动词）" % TARGET)
    print()
    print("  速度        %.2f 词/秒" % speed if speed > 0 else "  速度        计算中…")
    print("  预计剩余    %s" % (fmt(left) if (left and not done) else ("已结束" if done else "--")))
    print("  已运行      %s" % fmt(now - start))
    print()
    print("-" * 64)
    for name, e, t in decks:
        print("  %-6s %s %5.1f%%   %d / %d" % (name, bar(e, t, 22), e / t * 100 if t else 0, e, t))
    print("-" * 64)
    print("  有图文件 %d / %d   全库启用 %d (%.1f%%)"
          % (withimg, total_all, pass_all, pass_all / total_all * 100 if total_all else 0))
    print()
    print("  每秒刷新 · Ctrl+C 退出")
    sys.stdout.flush()

    prev, prev_t = searched, now
    time.sleep(2)
