# -*- coding: utf-8 -*-
"""图库补图进度 — 独立 CMD 窗口实时显示。

用法（backend 目录下）：
    .venv\\Scripts\\python.exe tools\\search_progress.py
"""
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


def q(sql, args=()):
    con = sqlite3.connect(DB, timeout=20)
    try:
        r = con.execute(sql, args).fetchone()
        return r[0] if r else 0
    finally:
        con.close()


def bar(done, total, width=36):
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


TARGET = 656          # 本轮要搜的词数（脚本启动时打印的）
base = None           # 本窗口启动时的计数
prev_img = None
prev_t = None
start = time.time()

while True:
    try:
        cur = q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND image_source='pixabay_search'")
        en = q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND "
               "(image_audit=1 OR (image_audit=0 AND image_audit2=1) OR image_manual=1)")
        tot = q("SELECT COUNT(*) FROM words WHERE deck_id=2")
        withimg = q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND image_url IS NOT NULL AND image_url<>''")
        pending = q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND image_url IS NOT NULL "
                    "AND image_url<>'' AND NOT (image_audit=1 OR (image_audit=0 AND image_audit2=1) "
                    "OR image_manual=1)")
    except Exception as e:
        print("读库失败:", e)
        time.sleep(3)
        continue

    if base is None:
        base = cur
    done = max(0, cur - base)
    now = time.time()
    speed = 0.0
    if prev_img is not None and now > prev_t:
        speed = (cur - prev_img) / (now - prev_t)
    left = (TARGET - done) / speed if speed > 0.3 else 0

    os.system("cls")
    print("=" * 64)
    print("            VocaFlash 图库补图 · 实时进度")
    print("=" * 64)
    print()
    print("  本轮搜索    %s %5.1f%%" % (bar(done, TARGET), done / TARGET * 100 if TARGET else 0))
    print("              %d / %d 词" % (done, TARGET))
    print()
    print("  速度        %.2f 词/秒" % speed if speed > 0 else "  速度        计算中…")
    print("  预计剩余    %s" % (fmt(left) if left else "--"))
    print("  已运行      %s" % fmt(now - start))
    print()
    print("-" * 64)
    print("  专升本覆盖  %s %5.1f%%" % (bar(en, tot), en / tot * 100 if tot else 0))
    print("              %d / %d 词已启用配图" % (en, tot))
    print()
    print("  有图文件    %d / %d" % (withimg, tot))
    print("  待审核      %d 张（跑完会自动审核）" % pending)
    print("-" * 64)
    print()
    print("  每秒刷新 · Ctrl+C 退出")
    sys.stdout.flush()

    prev_img, prev_t = cur, now
    time.sleep(2)
