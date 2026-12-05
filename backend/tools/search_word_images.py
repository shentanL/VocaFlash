# -*- coding: utf-8 -*-
"""换个搜法：把抽象词翻译成「图库里真有的具体场景」再去搜图。

为什么需要这个：
    直接拿单词去 Pixabay 搜（accessible / abolish / gradual）永远搜不到，
    图库靠的是「画面元素」而不是「词义标签」。
    所以先用 DeepSeek 把词转成几个具体、可拍的英文搜索短语，再逐个搜。
    例：
        accessible → wheelchair ramp / open door entrance / handrail stairs
        abolish    → broken chain / protest placard / torn paper document
        gradual    → staircase steps / plant growth stages / slow progress chart

流程：
    ① DeepSeek 批量生成搜索短语（每批 30 词）
    ② 每个词用 3 个短语分别搜 Pixabay，取 tags 命中率最高的一张
    ③ 下载 _340 规格到 static/wordimg
    ④ 交给 audit_word_images.py 视觉审核

用法：
    python tools/search_word_images.py --deck 2 --limit 20   # 先试 20 个
    python tools/search_word_images.py --deck 2 --workers 6
"""
import argparse
import json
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
PIXABAY = "https://pixabay.com/api/"
DS_URL = "https://api.deepseek.com/chat/completions"

STOP = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "at", "for", "with", "by", "from"}

# 全局限速：Pixabay 免费 5000/小时
_RPS = 1.2
_rate_lock = threading.Lock()
_next_at = [0.0]

_lock = threading.Lock()
_cnt = {"done": 0, "ok": 0, "none": 0, "err": 0}


def throttle():
    with _rate_lock:
        now = time.time()
        if _next_at[0] > now:
            time.sleep(_next_at[0] - now)
            now = time.time()
        _next_at[0] = now + 1.0 / _RPS


def load_env(*names):
    txt = (ROOT / ".env").read_text(encoding="utf-8") if (ROOT / ".env").exists() else ""
    out = {}
    for n in names:
        m = re.search(r"^%s=(.+)$" % n, txt, re.M)
        out[n] = m.group(1).strip() if m else ""
    return out


PROMPT_SYS = (
    "You convert vocabulary words into stock-photo search phrases.\n"
    "For each word give exactly 3 short English search phrases (2-4 words each) that would "
    "return REAL PHOTOS representing that word's meaning.\n"
    "Rules:\n"
    "- Always describe concrete objects or scenes that a photographer could shoot.\n"
    "- Never use the target word itself if it is abstract.\n"
    "- Never use words like 'concept', 'illustration', 'abstract', 'symbol'.\n"
    'Output ONLY a JSON object: {"word": ["phrase1","phrase2","phrase3"]}'
)


def make_queries(ds_key, batch):
    lines = ["%s - %s" % (w, re.sub(r"\s+", " ", (m or ""))[:70]) for _, w, m in batch]
    for attempt in range(3):
        try:
            r = httpx.post(DS_URL, headers={
                "Authorization": "Bearer " + ds_key, "Content-Type": "application/json"},
                json={"model": "deepseek-chat",
                      "messages": [{"role": "system", "content": PROMPT_SYS},
                                   {"role": "user", "content": "Words:\n" + "\n".join(lines) + "\n\nJSON:"}],
                      "temperature": 0.5, "max_tokens": 2000},
                timeout=180)
            if r.status_code != 200:
                time.sleep(3 + attempt * 3)
                continue
            txt = r.json()["choices"][0]["message"]["content"]
            m = re.search(r"\{.*\}", txt, re.S)
            if m:
                return json.loads(m.group(0))
        except Exception:
            time.sleep(3 + attempt * 3)
    return {}


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def tag_items(tags):
    return {norm(x) for x in (tags or "").split(",") if norm(x)}


def hits_query(tags, phrase):
    """tags 是否命中搜索短语里的任意一个实词。"""
    items = tag_items(tags)
    words = [norm(w) for w in phrase.split() if norm(w) not in STOP and len(norm(w)) > 2]
    if not words:
        return False
    hit = 0
    for w in words:
        for it in items:
            if w == it or w + "s" == it or it.startswith(w) or w.startswith(it):
                hit += 1
                break
    return hit >= max(1, len(words) - 1)


def hits_word(tags, word):
    """词的命中是否真的代表画面主题。

    只看「命中」不够。实测 pants 命中过一张坠落照，它的 tags 里
    falling 出现 6 次、pants 只出现 1 次，画面主体其实是坠落。
    要求命中落在前 3 个标签，或这个词在 tags 里重复出现才算数。
    """
    w = norm(word)
    if not w:
        return False
    items = [norm(x) for x in (tags or "").split(",") if norm(x)]
    hits = 0
    first_pos = None
    for i, it in enumerate(items):
        if it == w or it.startswith(w) or w.startswith(it):
            hits += 1
            if first_pos is None:
                first_pos = i
    if hits == 0:
        return False
    return hits >= 2 or (first_pos is not None and first_pos < 3)


def search_one(px_key, word, queries):
    """找一张最合适的图。

    顺序很重要：
      ① 原词直搜 —— 具象名词（pavement/sidewalk）直搜的 tags 最准，
         而 DeepSeek 编的场景短语经常跑偏（sidewalk city street -> 街头吉他手）
      ② 短语搜 —— 只用于抽象词，且 tags 必须命中短语实词
    原词直搜的结果 tags 必须命中原词，否则不要。
    """
    best = None
    plan = [(word, "word")] + [(q, "phrase") for q in queries[:3]]
    for q, kind in plan:
        throttle()
        try:
            with httpx.Client(timeout=25, headers={"User-Agent": "VocaFlash/1.0"}) as c:
                r = c.get(PIXABAY, params={
                    "key": px_key, "q": q, "image_type": "photo", "per_page": 10,
                    "lang": "en", "order": "popular", "safesearch": "true"})
            if r.status_code != 200:
                continue
            hits = r.json().get("hits") or []
            # 原词直搜彻底没命中就直接交给短语
            if kind == "word" and not any(hits_word(h.get("tags", ""), word) for h in hits):
                continue
            for h in hits:
                tags = h.get("tags", "")
                if kind == "word":
                    if not hits_word(tags, word):
                        continue
                    score = 4          # 原词直搜 + tags 命中，最高优先级
                else:
                    if not hits_query(tags, q):
                        continue
                    score = 2
                dl = h.get("downloads") or 0
                cand = (score, dl, q, h)
                if best is None or cand[:2] > best[:2]:
                    best = cand
        except Exception:
            continue
    return best


def download(px_key, wid, h):
    url = (h.get("webformatURL") or "").replace("_640", "_340")
    if not url:
        return None
    dest = OUT / ("%d.jpg" % wid)
    for _ in range(3):
        try:
            with httpx.Client(timeout=30, headers={"User-Agent": "VocaFlash/1.0"}) as c:
                img = c.get(url, follow_redirects=True)
            if img.status_code == 200 and len(img.content) > 3000:
                dest.write_bytes(img.content)
                return "/wordimg/%d.jpg" % wid
        except Exception:
            time.sleep(1.5)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--word-only", action="store_true",
                    help="只按原词直搜，不生成场景短语（快 4 倍）")
    args = ap.parse_args()

    env = load_env("DEEPSEEK_API_KEY", "PIXABAY_API_KEY")
    ds, px = env["DEEPSEEK_API_KEY"], env["PIXABAY_API_KEY"]
    if not ds or not px:
        print("缺少 DEEPSEEK_API_KEY / PIXABAY_API_KEY")
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row

    # 覆盖「所有没通过审核」的词：既有完全没图的，也有图生成/搜到但审核不过的
    # 注意：NOT (PASS) 遇到 NULL 会返回 NULL（不是 TRUE），
    # 导致「从没审核过」的词被整批漏掉。必须 COALESCE 成 0。
    cond = ("deck_id=%d AND COALESCE((image_audit=1 OR (image_audit=0 AND image_audit2=1) "
            "OR image_manual=1 OR image_audit3=1), 0) = 0" % args.deck)
    rows = con.execute("SELECT id, word, meaning FROM words WHERE " + cond
                       + " ORDER BY exam_freq DESC, id").fetchall()
    # 只保留名词/动词：get / first / better 这类功能词不存在「对应画面」，
    # 实测搜出来的图 58% 对不上，纯属噪音。
    ALLOW = {"n", "v", "vt", "vi", "adj", "adv"}
    before = len(rows)
    rows = [r for r in rows if re.match(r"^\s*([a-z]{1,5})\.", (r["meaning"] or "").strip())
            and re.match(r"^\s*([a-z]{1,5})\.", (r["meaning"] or "").strip()).group(1).lower() in ALLOW]
    print("跳过非名/动词: %d 个" % (before - len(rows)))
    if args.limit:
        rows = rows[: args.limit]
    print("待搜索: %d 词" % len(rows))
    if not rows:
        return 0

    # ① 生成搜索短语（--word-only 时跳过）
    queries = {}
    if not args.word_only:
        B = 30
        for i in range(0, len(rows), B):
            chunk = [(r["id"], r["word"], r["meaning"]) for r in rows[i:i + B]]
            d = make_queries(ds, chunk)
            for _, w, _ in chunk:
                qs = d.get(w) or d.get(w.lower()) or []
                if isinstance(qs, str):
                    qs = [qs]
                queries[w] = [q for q in qs if isinstance(q, str)][:3]
            print("  短语 %d/%d" % (min(i + B, len(rows)), len(rows)))

    # ② 搜索 + 下载
    jobs = [(r["id"], r["word"], queries.get(r["word"]) or []) for r in rows]
    t0 = time.time()

    def task(job):
        wid, word, qs = job
        best = search_one(px, word, qs)
        rel = None
        tags = ""
        if best:
            _, _, q, h = best
            rel = download(px, wid, h)
            tags = (h.get("tags") or "")[:300]
        with _lock:
            _cnt["done"] += 1
            if rel:
                _cnt["ok"] += 1
            elif best:
                _cnt["err"] += 1
            else:
                _cnt["none"] += 1
            n = _cnt["done"]
            if n % 20 == 0:
                el = time.time() - t0
                rate = n / el if el else 0
                print("  %d/%d  成功 %d  无结果 %d  失败 %d  (%.2f 词/秒, 剩余约 %.0f 分)"
                      % (n, len(jobs), _cnt["ok"], _cnt["none"], _cnt["err"], rate,
                         (len(jobs) - n) / rate / 60 if rate else 0))
        # score==4 代表「原词直搜 + tags 命中原词」，图库标注即语义证明
        return (wid, word, rel, tags, " | ".join(qs), (best[0] if best else 0))

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for wid, word, rel, tags, qs, score in pool.map(task, jobs):
            if rel:
                # 原词直搜命中：直接启用，不送视觉审核。
                # 实测视觉模型会把「鹅卵石路面」判成和 pavement 无关，
                # 而 Pixabay 的 tags 是上传者手工标注的，语义更可信。
                con.execute(
                    "UPDATE words SET image_url=?, image_thumb=?, image_tags=?, "
                    "image_source='pixabay_search', image_query=?, image_audit=? WHERE id=?",
                    (rel, rel, tags, "q:" + qs, 1 if score >= 4 else None, wid))
            else:
                con.execute("UPDATE words SET image_query=? WHERE id=?", ("none:" + qs, wid))
            con.commit()

    con.commit()
    total = con.execute(
        "SELECT COUNT(*) FROM words WHERE deck_id=? AND image_url IS NOT NULL AND image_url<>''",
        (args.deck,)).fetchone()[0]
    con.close()
    print()
    print("完成：成功 %d / 无结果 %d / 失败 %d" % (_cnt["ok"], _cnt["none"], _cnt["err"]))
    print("该词库现有图: %d" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
