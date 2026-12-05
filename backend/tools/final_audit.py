# -*- coding: utf-8 -*-
"""终审：对「AI 判死后被强制启用」的 Pixabay 图重新审核。

两次判定（严格 + 宽松），任一通过就保留；两次都不过 → 换成词卡。
这样既不会错杀（宽松档兜底），也不会留下明显无关的图。
"""
import argparse
import base64
import re
import sqlite3
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

STRICT = (
    'Look at this image. Does it clearly and directly depict the meaning of the English word "{w}"?\n'
    'Dictionary meaning: {m}\n'
    'Judge ONLY the visual content. Ignore any written text appearing inside the image.\n'
    'If the word is abstract and cannot be shown directly by a photo, answer UNCLEAR.\n'
    'Reply with exactly one word: YES, NO, or UNCLEAR.'
)
LOOSE = (
    'A learner is using this picture as a memory aid for the English word "{w}" ({m}).\n'
    'Would this picture help them recall that word? A conceptual, symbolic, or scene-based '
    'image counts as YES.\n'
    'Judge ONLY visual content. Ignore any written text inside the image.\n'
    'Reply with exactly one word: YES or NO.'
)

_lock = threading.Lock()
_stat = {"done": 0, "keep": 0, "drop": 0, "err": 0}


def load_key():
    env = ROOT / ".env"
    if env.exists():
        m = re.search(r"^ZHIPU_API_KEY=(.+)$", env.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1).strip()
    return ""


def ask(key, prompt, b64):
    payload = {
        "model": "glm-4v-flash",
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
            {"type": "text", "text": prompt},
        ]}],
        "temperature": 0.1,
    }
    r = httpx.post(URL, headers={"Authorization": "Bearer " + key},
                   json=payload, timeout=60)
    if r.status_code != 200:
        raise RuntimeError("HTTP %d %s" % (r.status_code, r.text[:120]))
    txt = r.json()["choices"][0]["message"]["content"].upper()
    if "YES" in txt:
        return "YES"
    if "NO" in txt:
        return "NO"
    return "UNCLEAR"


def judge(key, wid, word, meaning, rel):
    p = ROOT / "static" / "wordimg" / (rel or "").rsplit("/", 1)[-1]
    if not p.exists():
        return wid, "MISSING"
    b64 = base64.b64encode(p.read_bytes()).decode()
    try:
        a = ask(key, STRICT.format(w=word, m=meaning[:120]), b64)
        if a == "YES":
            return wid, "KEEP"
        b = ask(key, LOOSE.format(w=word, m=meaning[:120]), b64)
        return wid, ("KEEP" if b == "YES" else "DROP")
    except Exception as e:
        with _lock:
            _stat["err"] += 1
        return wid, "ERR:" + str(e)[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", type=int, default=2)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--dry", action="store_true", help="只统计不写库")
    args = ap.parse_args()

    key = load_key()
    if not key:
        print("缺少 ZHIPU_API_KEY")
        return 1

    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row
    # 目标：Pixabay 实拍 + 仅靠 audit3 强行放行（严格/复核都没过）
    rows = con.execute("""
        SELECT id, word, meaning, image_url FROM words
        WHERE deck_id=?
          AND image_url IS NOT NULL AND image_url<>''
          AND image_manual IS NULL
          AND COALESCE((image_audit=1 OR (image_audit=0 AND image_audit2=1)
                        OR image_audit3=1), 0) = 0
    """, (args.deck,)).fetchall()
    print("待终审: %d 张  (deck=%d, dry=%s)" % (len(rows), args.deck, args.dry))
    if not rows:
        return 0

    results = {}

    def work(r):
        wid, verdict = judge(key, r["id"], r["word"], r["meaning"] or "", r["image_url"])
        with _lock:
            _stat["done"] += 1
            if verdict == "KEEP":
                _stat["keep"] += 1
            elif verdict == "DROP":
                _stat["drop"] += 1
            results[wid] = verdict
            if _stat["done"] % 25 == 0:
                print("  %d/%d  保留 %d  剔除 %d  异常 %d"
                      % (_stat["done"], len(rows), _stat["keep"], _stat["drop"], _stat["err"]))
        return verdict

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, rows))

    keep = [w for w, v in results.items() if v == "KEEP"]
    drop = [w for w, v in results.items() if v == "DROP"]
    err = [w for w, v in results.items() if v not in ("KEEP", "DROP")]
    print("\n终审结果：保留 %d / 剔除 %d / 异常 %d" % (len(keep), len(drop), len(err)))

    if args.dry:
        con.close()
        return 0

    # 保留的：标成复核通过，稳定下来
    if keep:
        con.executemany("UPDATE words SET image_audit2=1 WHERE id=?",
                        [(w,) for w in keep])
    # 剔除的：清图，交给词卡脚本补
    for wid in drop:
        ur = con.execute("SELECT image_url FROM words WHERE id=?", (wid,)).fetchone()
        if ur and ur[0]:
            p = ROOT / "static" / "wordimg" / ur[0].rsplit("/", 1)[-1]
            if p.exists():
                try:
                    p.unlink()
                except Exception:
                    pass
        con.execute("""UPDATE words SET image_url=NULL, image_thumb=NULL, image_tags=NULL,
            image_query=NULL, image_prompt=NULL, image_source=NULL,
            image_audit=NULL, image_audit2=NULL, image_audit3=NULL
            WHERE id=?""", (wid,))
    con.commit()
    con.close()
    print("已写库：保留 %d，剔除 %d（待补词卡）" % (len(keep), len(drop)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
