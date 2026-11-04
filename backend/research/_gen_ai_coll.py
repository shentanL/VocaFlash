# -*- coding: utf-8 -*-
"""AI 生成词搭配(阶段2): 为真题高频词(exam_freq>0)里未被真题词组库覆盖的词,
生成常考搭配(每词 3-4 条, phrase+中文)。断点续跑: 已生成词跳过。

用法: python research/_gen_ai_coll.py [freq|all]
输出: research/ai_coll.json  {"count": n, "map": {word: [{p,m}]}}
"""
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
import httpx

_URL = "https://api.deepseek.com/chat/completions"
_MODEL = "deepseek-chat"

def load_key():
    envp = BASE / ".env"
    if envp.exists():
        for ln in envp.read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if ln.startswith("DEEPSEEK_API_KEY="):
                return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("DEEPSEEK_API_KEY", "")

KEY = load_key()
assert KEY, "backend/.env 缺 DEEPSEEK_API_KEY"

db = sqlite3.connect(BASE / "vocabflash.db")
deck_id = db.execute("SELECT id FROM decks WHERE key='zhuanshengben'").fetchone()[0]
rows = db.execute(
    "SELECT word, meaning, exam_freq FROM words WHERE deck_id=?", (deck_id,)).fetchall()

bank = json.loads((BASE / "research/bank_coll.json").read_text(encoding="utf-8"))["map"]

scope = sys.argv[1] if len(sys.argv) > 1 else "freq"
targets = []
for w, meaning, freq in rows:
    if w.lower() in bank:
        continue
    if scope == "freq" and not (freq and freq > 0):
        continue
    targets.append({"w": w, "m": (meaning or "")[:60], "f": freq or 0})
# 高频优先
targets.sort(key=lambda x: -x["f"])
print(f"待生成词: {len(targets)} (scope={scope}, 已跳过 bank 覆盖)")

OUT = BASE / "research/ai_coll.json"
done_map = {}
if OUT.exists():
    done_map = json.loads(OUT.read_text(encoding="utf-8"))["map"]

stem_cache = {}
def stem_ok(t: str, base: str) -> bool:
    key = (t, base)
    if key in stem_cache:
        return stem_cache[key]
    t = t.lower().rstrip("'")
    b = base.lower()
    ok = t == b
    if not ok:
        for suf in ("ing", "ed", "es", "s", "d"):
            if len(t) > len(suf) and t.endswith(suf) and t[:len(t) - len(suf)] == b:
                ok = True
                break
        if not ok and t.endswith("ying") and t[:-4] + "y" == b:
            ok = True
        if not ok and t.endswith("ied") and t[:-3] + "y" == b:
            ok = True
        if not ok and b.endswith("e") and t == b + "ing":
            ok = True
    stem_cache[key] = ok
    return ok

PROMPT = """你是专升本英语词汇老师。给下面的单词各写【常考搭配/词组】(考试最高频的 3-4 个)：
要求：
1. 只写真实高频搭配(动词+介词/不定式、名词+常用动词/介词、形容词+介词、固定短语)，不编造
2. 搭配里必须包含该单词本身或其变形(如 decide→deciding/decision 不算搭配主词，须含 decide/decided)
3. 中文释义简短
4. 按"最常考"排序
5. 只输出 JSON 数组，格式：
[{"w":"decide","phrases":[{"p":"decide to do sth","m":"决定做某事"},{"p":"decide on","m":"选定；决定"}]}]
不要输出任何其它文字。

单词列表(含释义提示)：
{words}"""

BATCH = 40
def call(words):
    prompt = PROMPT.format(words="\n".join(f"{x['w']} - {x['m']}" for x in words))
    for _ in range(2):
        try:
            r = httpx.post(_URL, headers={"Authorization": f"Bearer {KEY}",
                                          "Content-Type": "application/json"},
                           json={"model": _MODEL, "messages": [{"role": "user", "content": prompt}],
                                 "max_tokens": 2600, "temperature": 0.5}, timeout=120)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print("  retry:", str(e)[:80])
            time.sleep(3)
    return ""

def extract(text):
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except Exception:
        return []
    out = []
    for item in data or []:
        w = (item.get("w") or "").strip().lower()
        ph = []
        for x in (item.get("phrases") or [])[:5]:
            p = (x.get("p") or "").strip()
            mm = (x.get("m") or "").strip()
            if not p or not mm or len(p) < 3:
                continue
            ph.append({"p": p, "m": mm[:40]})
        if w and ph:
            out.append({"w": w, "phrases": ph})
    return out

todo = [x for x in targets if x["w"].lower() not in done_map]
print(f"本次实际待生成(续跑跳过 {len(targets)-len(todo)}): {len(todo)}")
t0 = time.time()
for bi in range(0, len(todo), BATCH):
    batch = todo[bi:bi + BATCH]
    text = call(batch)
    items = extract(text)
    got = {it["w"].lower(): it["phrases"] for it in items}
    # 词干匹配兜底: 模型返回词形不同也收录(按词干找 batch 主词)
    ok_new = 0
    for x in batch:
        wl = x["w"].lower()
        if wl in done_map:
            continue
        ph = got.get(wl)
        if not ph:
            for cand, lst in got.items():
                if cand != wl and stem_ok(cand, wl) and cand in [b["w"].lower() for b in batch]:
                    ph = lst
                    break
        if ph:
            done_map[wl] = ph
            ok_new += 1
    if bi % 200 == 0 or not batch:
        print(f"  批 {bi//BATCH}: +{ok_new} 词, 累计 {len(done_map)}/{len(targets)}")
    # 增量落盘(防中断丢进度)
    if bi % 200 == 0 or bi + BATCH >= len(todo):
        OUT.write_text(json.dumps({"count": len(done_map), "map": done_map},
                                  ensure_ascii=False), encoding="utf-8")
    time.sleep(0.3)

OUT.write_text(json.dumps({"count": len(done_map), "map": done_map}, ensure_ascii=False), encoding="utf-8")
el = (time.time() - t0) / 60
print(f"完成: {len(done_map)} 词 | 用时 {el:.1f} 分钟 | 输出 {OUT}")
for w in list(done_map)[:5]:
    print("  ", w, "->", [(x["p"], x["m"]) for x in done_map[w]][:3])
