# -*- coding: utf-8 -*-
"""清理「会产生错误联想」的配图。

和之前的 audit 不同：之前问「这张图是否相关」，模型倾向宽容放行；
这里问「这张图会不会让学习者记错这个词」，BAD 即清掉换词卡。

重点抓三类：
  1. 图与词义无关（brand -> 汽车排挡杆）
  2. 语义歧义（sock 释义是「重击」，图却是袜子）
  3. 抽象词硬配图（multiple -> 云层）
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

PASS = ("(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR "
        "((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))")

PROMPT = (
    'A Chinese student is memorizing the English word "{w}".\n'
    'The dictionary says: {m}\n'
    'They see this picture on the back of the word card.\n'
    '\n'
    'Could this picture make them form a WRONG association with this word?\n'
    'Answer YES if the picture is unrelated, or matches a different sense than above, '
    'or the word is abstract and the picture is arbitrary.\n'
    'Answer NO if a learner would look at it and think of the right meaning.\n'
    '\n'
    'Reply with exactly one word: YES or NO.'
)

_lock = threading.Lock()
_stat = {"done": 0, "good": 0, "bad": 0, "err": 0}


def load_key():
    env = ROOT / ".env"
    if env.exists():
        m = re.search(r"^ZHIPU_API_KEY=(.+)$", env.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1).strip()
    return ""



def _verdict(txt):
    """模型有时回 'NO.' / 'YES, ...'，取首个单词判定。"""
    parts = (txt or "").strip().split()
    if not parts:
        return ""
    head = parts[0].strip(".,!:;").upper()
    if head.startswith("YES"):
        return "YES"
    if head.startswith("NO"):
        return "NO"
    return ""


def judge(key, word, meaning, rel):
    p = ROOT / "static" / "wordimg" / (rel or "").rsplit("/", 1)[-1]
    if not p.exists():
        return "MISSING"
    b64 = base64.b64encode(p.read_bytes()).decode()
    payload = {
        "model": "glm-4v-flash",
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
            {"type": "text", "text": PROMPT.format(w=word, m=(meaning or "")[:150])},
        ]}],
        "temperature": 0.1,
    }
    for attempt in range(3):
        try:
            r = httpx.post(URL, headers={"Authorization": "Bearer " + key},
                           json=payload, timeout=60)
            if r.status_code != 200:
                raise RuntimeError("HTTP %d" % r.status_code)
            txt = r.json()["choices"][0]["message"]["content"].upper()
            if _verdict(txt) == "YES":
                return "BAD"
            if _verdict(txt) == "NO":
                return "GOOD"
            raise RuntimeError("unparsable: " + txt[:40])
        except Exception as e:
            if attempt == 2:
                return "ERR:" + str(e)[:50]
            import time
            time.sleep(2 + attempt * 2)
    return "ERR"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", type=int, default=0, help="0=全部")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    key = load_key()
    if not key:
        print("缺少 ZHIPU_API_KEY")
        return 1

    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row

    cond = ("image_url IS NOT NULL AND image_url<>'' "
            "AND image_source IN ('pixabay','pixabay_search') AND " + PASS)
    if args.deck:
        cond = "deck_id=%d AND " % args.deck + cond
    rows = con.execute("SELECT id, word, meaning, image_url, deck_id FROM words WHERE "
                       + cond + " ORDER BY deck_id, id").fetchall()
    if args.limit:
        rows = rows[: args.limit]
    print("待检: %d 张实拍（dry=%s）" % (len(rows), args.dry))
    if not rows:
        return 0

    bad_ids = []

    def work(r):
        v = judge(key, r["word"], r["meaning"] or "", r["image_url"])
        with _lock:
            _stat["done"] += 1
            if v == "GOOD":
                _stat["good"] += 1
            elif v == "BAD":
                _stat["bad"] += 1
                bad_ids.append(r["id"])
            else:
                _stat["err"] += 1
            n = _stat["done"]
            if n % 100 == 0:
                print("  %d/%d  GOOD %d  BAD %d  异常 %d"
                      % (n, len(rows), _stat["good"], _stat["bad"], _stat["err"]))
        return v

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, rows))

    print("\n结果：GOOD %d / BAD %d / 异常 %d"
          % (_stat["good"], _stat["bad"], _stat["err"]))
    print("误配率 %.1f%%" % (_stat["bad"] / max(1, _stat["done"]) * 100))

    if args.dry:
        con.close()
        return 0

    # BAD 的清图，交给词卡脚本补
    for wid in bad_ids:
        row = con.execute("SELECT image_url FROM words WHERE id=?", (wid,)).fetchone()
        if row and row[0]:
            p = ROOT / "static" / "wordimg" / row[0].rsplit("/", 1)[-1]
            if p.exists():
                try:
                    p.unlink()
                except Exception:
                    pass
        con.execute("""UPDATE words SET image_url=NULL, image_thumb=NULL, image_tags=NULL,
            image_prompt=NULL, image_source=NULL,
            image_audit=NULL, image_audit2=NULL, image_audit3=NULL
            WHERE id=?""", (wid,))
    con.commit()
    con.close()
    print("已清图 %d 张，待补词卡" % len(bad_ids))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
