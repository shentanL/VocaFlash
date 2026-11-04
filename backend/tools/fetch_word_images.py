# -*- coding: utf-8 -*-
"""批量给单词配图（Pixabay）。

设计要点：
1. 只处理可视觉化的词性（n / v / adj），跳过 adv / prep / conj / pron 等抽象词；
2. 相关性过滤：结果的 tags 必须命中搜索词，命中不了视为「抽象词」直接跳过 ——
   这是「抽象词不配图」的落地方式，避免配上驴唇不对马嘴的图；
3. 只存 URL（Pixabay CDN），不下载图片，省磁盘也省时间；
4. 断点续跑：image_query 已填过的词不再请求；
5. 限速：Pixabay 免费 5000 次/小时，这里控制在 ~3 次/秒以内。

用法：
  python tools/fetch_word_images.py            # 全量
  python tools/fetch_word_images.py --limit 50 # 先跑 50 个看看
  python tools/fetch_word_images.py --deck 2   # 只跑专升本
"""
import argparse
import os
import re
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
API = "https://pixabay.com/api/"

OUT = ROOT / "static" / "wordimg"

# 只配名词/动词。实测形容词、副词、连词配出来的图大量不符
# （cold → 幻想雕塑、decide → 微笑女人、because → 风车），宁可不配。
ALLOW_POS = {"n", "v", "vt", "vi"}


def load_key() -> str:
    env = ROOT / ".env"
    if env.exists():
        m = re.search(r"^PIXABAY_API_KEY=(.+)$", env.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1).strip()
    return os.environ.get("PIXABAY_API_KEY", "").strip()


def first_pos(meaning: str) -> str:
    m = re.match(r"^\s*([a-z]{1,5})\.", (meaning or "").strip())
    return m.group(1).lower() if m else ""


def norm(w: str) -> str:
    """比较 tags 用的归一化。"""
    return re.sub(r"[^a-z]", "", (w or "").lower())


def tag_items(tags: str) -> set:
    """tags 拆成独立项（不是整串）。"""
    return {norm(x) for x in (tags or "").split(",") if norm(x)}


def tag_hits(tags: str, word: str) -> bool:
    """精确项匹配：允许单复数/-ing/-ed 变形，但不允许子串误命中。

    子串匹配会把 big 命中 "big ben"（大本钟）、把 because 命中
    "rank because"，实测准确率只有五成多，所以按逗号拆项比对。
    """
    items = tag_items(tags)
    w = norm(word)
    if not w:
        return False
    if w in items:
        return True
    cands = {w + "s", w + "es", w + "ed", w + "ing", w + "er", w + "d"}
    if w.endswith("y"):
        cands.add(w[:-1] + "ies")
    if w.endswith("e"):
        cands.add(w[:-1] + "ing")
        cands.add(w[:-1] + "ed")
    return bool(cands & items)


# ---- 全局令牌桶：Pixabay 免费额度 5000 次/小时 ≈ 1.39/s ----
# 之前没限速时 10 线程打到 17.6 词/秒（6.3 万/小时），90% 请求被 429 拒掉。
_RPS = 1.25
_rate_lock = threading.Lock()
_next_at = [0.0]


def throttle():
    """把全局请求速率压到 Pixabay 免费额度以内（约 4500 次/小时）。"""
    with _rate_lock:
        now = time.time()
        if _next_at[0] > now:
            time.sleep(_next_at[0] - now)
            now = time.time()
        _next_at[0] = now + 1.0 / _RPS


def process_one(key: str, wid: int, word: str):
    """单线程任务：搜索 → 挑图 → 下载。

    返回 (wid, word, rel_or_None, tags)；
    tags == "__RATE__" 表示限流/请求失败（不写库，下次重跑可补）。
    """
    throttle()
    try:
        with httpx.Client(timeout=30, headers={"User-Agent": "VocaFlash/1.0"}) as client:
            resp = None
            for attempt in range(3):
                resp = client.get(API, params={
                    "key": key, "q": word, "image_type": "photo",
                    "safesearch": "true", "per_page": 10, "lang": "en",
                    "order": "popular",
                })
                if resp.status_code == 429:
                    # 撞到小时配额：退避后重试，别直接丢词
                    time.sleep(30 + attempt * 30)
                    throttle()
                    continue
                break
            if resp is None or resp.status_code != 200:
                return (wid, word, None, "__RATE__")
            data = resp.json()
            matched = [h for h in (data.get("hits") or []) if tag_hits(h.get("tags", ""), word)]
            if not matched:
                return (wid, word, None, "")
            matched.sort(key=lambda h: h.get("downloads") or 0, reverse=True)
            h = matched[0]
            # webformatURL 只活 24h → 必须落盘；用 _340 规格省空间
            url = (h.get("webformatURL") or "").replace("_640", "_340")
            dest = OUT / ("%d.jpg" % wid)
            for _ in range(3):
                try:
                    img = client.get(url, follow_redirects=True)
                    if img.status_code == 200 and len(img.content) > 3000:
                        dest.write_bytes(img.content)
                        return (wid, word, "/wordimg/%d.jpg" % wid,
                                (h.get("tags") or "")[:300])
                except Exception:
                    time.sleep(1)
    except Exception:
        pass
    return (wid, word, None, "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--deck", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.34, help="每次请求间隔秒")
    ap.add_argument("--workers", type=int, default=6, help="并发线程数")
    args = ap.parse_args()

    key = load_key()
    if not key:
        print("缺少 PIXABAY_API_KEY（写在 backend/.env）")
        return 1
    if len(key) < 20:
        print("警告：API key 长度异常（%d 字符）" % len(key))

    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row

    where = ["(image_query IS NULL OR image_query = '')"]
    params = []
    if args.deck:
        where.append("deck_id = ?")
        params.append(args.deck)
    sql = "SELECT id, word, meaning, deck_id FROM words WHERE " + " AND ".join(where) + " ORDER BY deck_id, id"
    rows = con.execute(sql, params).fetchall()

    # 词性过滤（在 Python 侧做，便于统计跳过原因）
    todo, skipped_pos = [], []
    for r in rows:
        w = r["word"] or ""
        # 专有名词一律不配：搜 American 会返回「American Eskimo Dog」，
        # 搜 Asia 会返回「asian children fishing」，实测全是错的。
        if w[:1].isupper():
            skipped_pos.append(r)
        elif first_pos(r["meaning"]) in ALLOW_POS:
            todo.append(r)
        else:
            skipped_pos.append(r)

    # 非名/动词标记为「已判定」，避免下次重复扫
    if skipped_pos:
        con.executemany("UPDATE words SET image_query='-' WHERE id=?",
                        [(r["id"],) for r in skipped_pos])
        con.commit()

    if args.limit:
        todo = todo[: args.limit]

    print("待处理: %d 词（跳过词性: %d）" % (len(todo), len(skipped_pos)))
    if not todo:
        print("没有需要处理的词")
        return 0

    ok = skipped = err = 0
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(key, r["id"], r["word"]) for r in todo]

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for n, (wid, word, rel, tags) in enumerate(
                pool.map(lambda a: process_one(*a), jobs), 1):
            if tags == "__RATE__":
                # 限流/请求失败：不写 image_query，下次重跑还能补
                err += 1
            elif rel:
                con.execute(
                    "UPDATE words SET image_url=?, image_thumb=?, image_tags=?, image_query=? WHERE id=?",
                    (rel, rel, tags, word, wid))
                con.commit()
                ok += 1
            else:
                con.execute("UPDATE words SET image_query=? WHERE id=?", (word, wid))
                con.commit()
                skipped += 1

            if n % 50 == 0:
                el = time.time() - t0
                rate = n / el if el else 0
                left = (len(todo) - n) / rate / 60 if rate else 0
                print("  %d/%d  有图 %d  跳过 %d  失败 %d  (%.1f 词/秒, 剩余约 %.0f 分钟)"
                      % (n, len(todo), ok, skipped, err, rate, left))


    con.commit()
    final = con.execute("SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''").fetchone()[0]
    con.close()
    print()
    print("完成：有图 %d / 跳过(无合适图) %d / 失败 %d" % (ok, skipped, err))
    print("全库当前有图单词总数: %d" % final)
    return 0


if __name__ == "__main__":
    sys.exit(main())
