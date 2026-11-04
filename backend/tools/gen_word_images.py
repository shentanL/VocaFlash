# -*- coding: utf-8 -*-
"""用 AI 生成补齐图库覆盖不到的单词配图。

背景：
    Pixabay 这类图库只能配「具象东西」——apple/dog/car 可以，
    although / ability / consequence 这类抽象词永远搜不到对的图，
    硬配就是中文环境下常见的「驴唇不对马嘴」。

    所以分两条腿走路：
      具象词 → 图库实拍图（已有 4304 张）
      其余   → CogView-3-Flash 按词义生成概念图（免费）

两阶段：
    ① DeepSeek 把「词 + 释义」转成一句英文视觉描述（可画的画面，不是释义）
    ② CogView 按描述生成图 → 下载 → 写库，标记 image_source='ai'
    ③ 交给 audit_word_images.py 做视觉审核（同现有流程）

用法：
    python tools/gen_word_images.py --limit 30          # 小批量试
    python tools/gen_word_images.py --workers 4         # 全量
    python tools/gen_word_images.py --regen-prompt      # 只重做描述
"""
import argparse
import json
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
OUT = ROOT / "static" / "wordimg"
DS_URL = "https://api.deepseek.com/chat/completions"
CV_URL = "https://open.bigmodel.cn/api/paas/v4/images/generations"

_lock = threading.Lock()
_cnt = {"done": 0, "ok": 0, "err": 0}


def load_env(*names):
    env = ROOT / ".env"
    txt = env.read_text(encoding="utf-8") if env.exists() else ""
    out = {}
    for n in names:
        m = re.search(r"^%s=(.+)$" % n, txt, re.M)
        out[n] = m.group(1).strip() if m else ""
    return out


PROMPT_SYS = (
    "You write visual descriptions for vocabulary flashcards. "
    "For each English word, describe ONE concrete picture that a text-to-image model can draw "
    "to represent that word's meaning.\n"
    "Rules:\n"
    "- Max 18 words per description, English only.\n"
    "- Describe a scene/object/action, NOT the definition.\n"
    "- Never include text, letters, or words inside the image idea.\n"
    "- For abstract words (although, ability, justice), use a simple symbolic scene.\n"
    'Output ONLY a JSON object mapping word -> description. No prose, no markdown.'
)


def make_prompts(ds_key, batch):
    """batch: [(id, word, meaning)] -> {word: description}"""
    lines = []
    for _, w, m in batch:
        mm = re.sub(r"\s+", " ", (m or ""))[:60]
        lines.append("%s - %s" % (w, mm))
    user = "Words:\n" + "\n".join(lines) + '\n\nOutput JSON:'
    for attempt in range(3):
        try:
            r = httpx.post(DS_URL, headers={
                "Authorization": "Bearer " + ds_key,
                "Content-Type": "application/json"},
                json={"model": "deepseek-chat",
                      "messages": [{"role": "system", "content": PROMPT_SYS},
                                   {"role": "user", "content": user}],
                      "temperature": 0.4, "max_tokens": 2500},
                timeout=180)
            if r.status_code != 200:
                time.sleep(3 + attempt * 3)
                continue
            txt = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            if not m:
                continue
            return json.loads(m.group(0))
        except Exception:
            time.sleep(3 + attempt * 3)
    return {}


def gen_one(cv_key, wid, word, prompt):
    """生成一张图并落盘。返回 (wid, rel_or_None)"""
    full = (prompt or word) + ", clean simple illustration, educational flashcard, no text, no letters"
    for attempt in range(3):
        try:
            with httpx.Client(timeout=180) as c:
                r = c.post(CV_URL, headers={
                    "Authorization": "Bearer " + cv_key,
                    "Content-Type": "application/json"},
                    json={"model": "cogview-3-flash", "prompt": full, "size": "768x768"})
                if r.status_code == 429:
                    time.sleep(15 + attempt * 15)
                    continue
                if r.status_code != 200:
                    time.sleep(3)
                    continue
                url = r.json()["data"][0]["url"]
                img = c.get(url, follow_redirects=True)
                if img.status_code == 200 and len(img.content) > 3000:
                    (OUT / ("%d.jpg" % wid)).write_bytes(img.content)
                    return (wid, "/wordimg/%d.jpg" % wid)
        except Exception:
            time.sleep(3 + attempt * 2)
    return (wid, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", type=int, default=40, help="每次批量生成多少个描述")
    ap.add_argument("--regen-prompt", action="store_true")
    ap.add_argument("--deck", type=int, default=0, help="只处理某个词库(1中考 2专升本 3四级)")
    args = ap.parse_args()
    deck_cond = " AND deck_id=%d" % args.deck if args.deck else ""

    env = load_env("DEEPSEEK_API_KEY", "ZHIPU_API_KEY")
    ds, cv = env["DEEPSEEK_API_KEY"], env["ZHIPU_API_KEY"]
    if not ds or not cv:
        print("缺少 DEEPSEEK_API_KEY / ZHIPU_API_KEY")
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row

    # ① 先补视觉描述
    where = "(image_url IS NULL OR image_url='')" + deck_cond
    if not args.regen_prompt:
        where += " AND (image_prompt IS NULL OR image_prompt='')"
    rows = con.execute(
        "SELECT id, word, meaning FROM words WHERE " + where
        + " ORDER BY exam_freq DESC, deck_id, id").fetchall()
    if args.limit:
        rows = rows[: args.limit]

    if rows:
        print("待生成描述: %d 词（%d 个一批）" % (len(rows), args.batch))
        for i in range(0, len(rows), args.batch):
            chunk = [(r["id"], r["word"], r["meaning"]) for r in rows[i:i + args.batch]]
            desc = make_prompts(ds, chunk)
            for wid, w, _ in chunk:
                d = (desc or {}).get(w) or desc.get(w.lower()) or ""
                con.execute("UPDATE words SET image_prompt=? WHERE id=?", (d or w, wid))
            con.commit()
            print("  描述 %d/%d" % (min(i + args.batch, len(rows)), len(rows)))
    else:
        # 描述早就生成好了，只是图没生成成功 —— 不能当成「没有需要处理的词」退出
        print("描述已就绪，直接进入生成阶段")

    # ② 生成图：范围 = 「还没有图 + 已有描述」的词，limit 只作用于这一步
    sql = ("SELECT id, word, image_prompt FROM words WHERE (image_url IS NULL OR image_url='') "
           "AND image_prompt IS NOT NULL AND image_prompt<>''" + deck_cond)
    if args.limit:
        sql += " LIMIT %d" % args.limit
    todo = con.execute(sql).fetchall()
    print("\n开始生成图片: %d 张（并发 %d）" % (len(todo), args.workers))
    t0 = time.time()

    def task(r):
        rel = gen_one(cv, r["id"], r["word"], r["image_prompt"])
        with _lock:
            _cnt["done"] += 1
            if rel[1]:
                _cnt["ok"] += 1
            else:
                _cnt["err"] += 1
            n = _cnt["done"]
            if n % 20 == 0:
                el = time.time() - t0
                rate = n / el if el else 0
                print("  %d/%d  成功 %d  失败 %d  (%.2f 张/秒, 剩余约 %.0f 分)"
                      % (n, len(todo), _cnt["ok"], _cnt["err"], rate,
                         (len(todo) - n) / rate / 60 if rate else 0))
        return (r["id"], r["word"], rel[1])

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for wid, word, rel in pool.map(task, todo):
            if rel:
                con.execute(
                    "UPDATE words SET image_url=?, image_thumb=?, "
                    "image_source='ai', image_query=? WHERE id=?",
                    (rel, rel, "ai:" + word, wid))
            con.commit()

    con.commit()
    n = con.execute("SELECT COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>''").fetchone()[0]
    con.close()
    print()
    print("完成：成功 %d / 失败 %d" % (_cnt["ok"], _cnt["err"]))
    print("全库有图: %d" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
