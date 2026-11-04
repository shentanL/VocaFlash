# -*- coding: utf-8 -*-
"""用视觉模型（GLM-4V-Flash）逐张审核单词配图是否真的对得上词义。

为什么需要这一步：
    在线图库只能按关键词 + tags 匹配，实测约 15% 配错
    （answer → 思考的人、ask → "ASK"霓虹招牌、American → 萨摩耶狗）。
    这些错图会直接污染记忆，所以要逐张看一遍。

判定写入 words.image_audit:
    1  通过（模型明确认为对得上）
    0  不通过（模型认为对不上，或说不清）
    NULL 未审核

用法：
    python tools/audit_word_images.py --limit 50       # 先跑 50 张看看
    python tools/audit_word_images.py --workers 6      # 全量
    python tools/audit_word_images.py --redo           # 重审已审过的
"""
import argparse
import base64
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
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

PROMPT = (
    'Look at this image. Does it clearly and directly depict the meaning of the English word "{w}"?\n'
    'Dictionary meaning: {m}\n'
    'Judge ONLY the visual content. Ignore any written text appearing inside the image.\n'
    'If the word is abstract and cannot be shown directly by a photo, answer UNCLEAR.\n'
    'Reply with exactly one word: YES, NO, or UNCLEAR.'
)

# 二次复核用「宽松标准」：严格审核误杀率实测 42%
# （age→老人与婴儿、afternoon→下午茶、act→THINK PLAN ACT 都被误杀），
# 所以对判 NO 的图再问一次「学习者能否用它联想这个词」，两次都 NO 才删。
PROMPT_LOOSE = (
    'A learner is using this picture as a memory aid for the English word "{w}" ({m}).\n'
    'Would this picture help them recall that word? A conceptual, symbolic, or scene-based '
    'image counts as YES — for example a photo of an elderly person and a baby is a good '
    'memory aid for "age".\n'
    'Judge ONLY visual content. Ignore any written text inside the image.\n'
    'Reply with exactly one word: YES or NO.'
)

# 第三档「最宽松」：用户要求尽量全覆盖，只要不是完全无关就留。
PROMPT_LENIENT = (
    'Image for the English word "{w}" ({m}).\n'
    'Is there ANY plausible visual connection between this picture and the word?\n'
    'Loose, indirect, symbolic or scene-based connections all count as YES.\n'
    'Answer NO only if the picture is clearly unrelated (e.g. a dog for the word "justice").\n'
    'Reply with exactly one word: YES or NO.'
)

_lock = threading.Lock()
_counter = {"done": 0, "yes": 0, "no": 0, "err": 0}


def load_key():
    env = ROOT / ".env"
    if env.exists():
        m = re.search(r"^ZHIPU_API_KEY=(.+)$", env.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1).strip()
    return ""


def img_path(rel: str) -> Path:
    """把 /wordimg/123.jpg 转成磁盘绝对路径。"""
    name = (rel or "").rsplit("/", 1)[-1]
    return ROOT / "static" / "wordimg" / name


def audit_one(key: str, wid: int, word: str, meaning: str, rel: str, mode: str = "strict"):
    p = img_path(rel)
    try:
        raw = p.read_bytes()
        if len(raw) < 2000:
            return (wid, 0, "file too small")
        b64 = base64.b64encode(raw).decode()
    except Exception as e:
        return (wid, 0, "read fail: %s" % str(e)[:40])

    tpl = {"strict": PROMPT, "loose": PROMPT_LOOSE, "lenient": PROMPT_LENIENT}.get(mode, PROMPT)
    prompt = tpl.format(w=word, m=(meaning or "")[:90])
    body = {
        "model": "glm-4v-flash",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
                {"type": "text", "text": prompt},
            ],
        }],
        "max_tokens": 12,
        "temperature": 0.1,
    }
    for attempt in range(3):
        try:
            r = httpx.post(URL, headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json"}, json=body, timeout=60)
            if r.status_code == 200:
                ans = (r.json()["choices"][0]["message"]["content"] or "").strip().upper()
                if "YES" in ans:
                    return (wid, 1, ans[:60])
                if "NO" in ans:
                    return (wid, 0, ans[:60])
                if "UNCLEAR" in ans:
                    return (wid, 0, ans[:60])
                return (wid, 0, "unparsed: " + ans[:50])
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 + attempt * 2)
                continue
            return (wid, None, "http %d" % r.status_code)
        except Exception:
            time.sleep(1.5 + attempt)
    return (wid, None, "network fail")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--recheck", action="store_true",
                    help="对初审判不通过的图，用宽松标准复核（写 image_audit2）")
    ap.add_argument("--lenient", action="store_true",
                    help="第三档最宽松审核：只剔除完全无关的图（写 image_audit3）")
    args = ap.parse_args()

    key = load_key()
    if not key:
        print("缺少 ZHIPU_API_KEY（写在 backend/.env）")
        return 1

    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    where = "image_url IS NOT NULL AND image_url<>''"
    if args.lenient:
        where += (" AND NOT (image_audit=1 OR (image_audit=0 AND image_audit2=1) "
                  "OR image_manual=1) AND image_audit3 IS NULL")
    elif args.recheck:
        where += " AND image_audit=0 AND image_audit2 IS NULL"
    elif not args.redo:
        where += " AND image_audit IS NULL"
    rows = con.execute(
        "SELECT id, word, meaning, image_url FROM words WHERE " + where
        + " ORDER BY deck_id, id").fetchall()
    if args.limit:
        rows = rows[: args.limit]

    total = len(rows)
    mode = "最宽松" if args.lenient else ("宽松复核" if args.recheck else "严格初审")
    print("待审核: %d 张（%s，并发 %d）" % (total, mode, args.workers))
    if not total:
        print("没有需要审核的图")
        return 0

    t0 = time.time()
    field = "image_audit3" if args.lenient else ("image_audit2" if args.recheck else "image_audit")
    audit_mode = "lenient" if args.lenient else ("loose" if args.recheck else "strict")

    def task(r):
        res = audit_one(key, r["id"], r["word"], r["meaning"], r["image_url"],
                        mode=audit_mode)
        with _lock:
            _counter["done"] += 1
            v = res[1]
            if v == 1:
                _counter["yes"] += 1
            elif v == 0:
                _counter["no"] += 1
            else:
                _counter["err"] += 1
            n = _counter["done"]
            if n % 50 == 0:
                el = time.time() - t0
                rate = n / el if el else 0
                print("  %d/%d  通过 %d  不通过 %d  失败 %d  (%.1f 张/秒, 剩余约 %.0f 分)"
                      % (n, total, _counter["yes"], _counter["no"], _counter["err"],
                         rate, (total - n) / rate / 60 if rate else 0))
        return res

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for wid, verdict, note in pool.map(task, rows):
            if verdict is None:
                continue        # 失败的不写，下次重审
            con.execute("UPDATE words SET %s=?, image_audit_note=? WHERE id=?" % field,
                        (verdict, note, wid))
            con.commit()

    con.commit()
    stat = con.execute(
        "SELECT image_audit, COUNT(*) FROM words WHERE image_url IS NOT NULL AND image_url<>'' "
        "GROUP BY image_audit").fetchall()
    con.close()
    print()
    print("审核完成，累计分布：")
    for v, n in stat:
        label = {1: "通过", 0: "不通过", None: "未审"}.get(v, str(v))
        print("  %-6s %d" % (label, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
