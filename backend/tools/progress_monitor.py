# -*- coding: utf-8 -*-
"""单词配图进度实时监控 —— 在新命令行窗口里跑。

用法（项目根 backend/ 下）：
    .venv/Scripts/python.exe tools/progress_monitor.py
"""
import os
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
IMG_DIR = ROOT / "static" / "wordimg"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def q(sql, args=()):
    con = sqlite3.connect(DB, timeout=20)
    try:
        cur = con.execute(sql, args)
        row = cur.fetchone()
        return row[0] if row else 0
    finally:
        con.close()


def bar(done, total, width=34):
    if not total:
        return "[" + "-" * width + "]"
    filled = int(width * done / total)
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def fmt_left(sec):
    if sec <= 0 or sec > 86400:
        return "--"
    m, s = divmod(int(sec), 60)
    h, m = divmod(m, 60)
    if h:
        return "%d 小时 %d 分" % (h, m)
    return "%d 分 %d 秒" % (m, s)


def disk_mb():
    try:
        n = 0
        for f in IMG_DIR.glob("*.jpg"):
            n += f.stat().st_size
        return n / 1024 / 1024
    except Exception:
        return 0.0


prev_img = None
prev_t = None
stall_since = None
started = time.time()
base_img = None   # 本窗口启动时的已配图数，用来算「本轮增量」
base_un = None    # 本窗口启动时的待处理数

while True:
    try:
        total = q("SELECT COUNT(*) FROM words")
        img = q("SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''")
        un = q("SELECT COUNT(*) FROM words WHERE (image_query IS NULL OR image_query='')")
        excluded = q("SELECT COUNT(*) FROM words WHERE image_query='-'")
        available = max(total - excluded, 1)
        ai_done = q("SELECT COUNT(*) FROM words WHERE image_source='ai'")
        ai_todo = q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND (image_url IS NULL OR image_url='')")
        audited = q("SELECT COUNT(*) FROM words WHERE image_audit IS NOT NULL")
        per_deck = {
            "中考": (q("SELECT COUNT(*) FROM words WHERE deck_id=1 AND image_url IS NOT NULL AND image_url<>''"),
                     q("SELECT COUNT(*) FROM words WHERE deck_id=1")),
            "专升本": (q("SELECT COUNT(*) FROM words WHERE deck_id=2 AND image_url IS NOT NULL AND image_url<>''"),
                     q("SELECT COUNT(*) FROM words WHERE deck_id=2")),
            "四级": (q("SELECT COUNT(*) FROM words WHERE deck_id=3 AND image_url IS NOT NULL AND image_url<>''"),
                    q("SELECT COUNT(*) FROM words WHERE deck_id=3")),
        }
    except Exception as e:
        print("读取数据库失败:", e)
        time.sleep(3)
        continue

    now = time.time()
    if base_img is None:
        base_img, base_un = img, max(un, 1)
    speed = 0.0
    if prev_img is not None and now > prev_t:
        speed = (img - prev_img) / (now - prev_t)
    left = un / speed if speed > 0.5 else 0

    # 判断是否已停（未处理数长时间不变）
    if prev_img is not None and img == prev_img:
        if stall_since is None:
            stall_since = now
    else:
        stall_since = None
    done = (stall_since is not None and (now - stall_since) > 90) or un == 0

    os.system("cls")
    print("=" * 62)
    print("           VocaFlash 单词配图 · 实时进度")
    print("=" * 62)
    print()
    print("  总进度   %s %5.1f%%" % (bar(img, total), img / total * 100 if total else 0))
    print("          已配图 %d / %d 词" % (img, total))
    print()
    print("  可配词   %s %5.1f%%" % (bar(img, available), img / available * 100))
    print("          已配 %d / 可配 %d（已排除形容词/副词/专有名词 %d 个）"
          % (img, available, excluded))
    print()
    print("  待处理   %d 词" % un)
    print()
    print("  速度     %.2f 词/秒" % speed if speed > 0 else "  速度     计算中…")
    print("  预计剩余 %s" % (fmt_left(left) if not done else "已结束"))
    print("  已运行   %s" % fmt_left(now - started))
    print()
    print("-" * 62)
    for name, (n, t) in per_deck.items():
        print("  %-6s %5d / %5d  %5.1f%%" % (name, n, t, n / t * 100 if t else 0))
    print("-" * 62)
    print("  AI 生成   %d 张已入库" % ai_done)
    print("  专升本待生成 %d 词" % ai_todo)
    print("  已过视觉审核 %d 张" % audited)
    print("  图片占用 %.1f MB    目录 static/wordimg" % disk_mb())
    print()
    if done:
        print("  >>> 抓取已结束（或已停止）。按 Ctrl+C 关闭窗口。")
    else:
        print("  每秒刷新 · Ctrl+C 退出")
    sys.stdout.flush()

    prev_img, prev_t = img, now
    time.sleep(2)
