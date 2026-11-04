# -*- coding: utf-8 -*-
"""名词可数性标注(2026-09): AI 批量判 C 可数 / U 不可数 / B 均可。
数据 app/data/word_countability.json; 用法 python research/_build_countability.py [--only N]
"""
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import httpx

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "vocabflash.db"
OUT = BASE / "app" / "data" / "word_countability.json"
URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"


def key():
    for p in (BASE / ".env", BASE.parent / ".env"):
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                ln = ln.strip()
                if ln.startswith("DEEPSEEK_API_KEY="):
                    return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


KEY = key()
assert KEY, "缺 DEEPSEEK_API_KEY"

PROMPT = """你是英语词典编纂专家。判断下面每个英文【名词】的可数性。

规则:
C = 可数名词(能被 a/an 修饰、有复数, 如 book/car/idea)
U = 不可数名词(不能加 a/an 或复数, 如 water/advice/information/money)
B = 既可数又不可数(不同含义下可数性不同, 或集合名词两可, 如 paper(纸U/论文C)、glass(玻璃U/玻璃杯C)、experience(经验U/经历C)、hair、time、work)

只输出一个 JSON 对象(键=单词, 值="C"/"U"/"B"之一), 不要解释、不要 markdown。
单词列表(格式: 词 - 名词义):
{words}"""


def nouns() -> list:
    c = sqlite3.connect(DB)
    rows = c.execute("SELECT word, meaning FROM words WHERE meaning LIKE 'n.%'").fetchall()
    c.close()
    out = []
    for w, m in rows:
        if w[0].isupper():
            continue   # 专名(国名/月份/民族)可数性不适用
        first = (m or "").split("；")[0].split("，")[0]
        first = re.sub(r"^n\.\s*", "", first)[:24]
        out.append((w, first))
    return out


def _chat(prompt, max_tokens=4000):
    for _ in range(3):
        try:
            r = httpx.post(URL, headers={"Authorization": f"Bearer {KEY}"},
                           json={"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                                 "max_tokens": max_tokens, "temperature": 0.1}, timeout=120)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            time.sleep(3)
    return ""


def build(only=0):
    words = nouns()
    if only:
        words = words[:only]
    done = {}
    if OUT.exists():
        done = json.loads(OUT.read_text(encoding="utf-8")).get("countability", {})
    todo = [(w, m) for w, m in words if w not in done]
    print(f"名词 {len(words)} | 已标 {len(done)} | 本次 {len(todo)}", flush=True)
    BATCH = 50
    for bi in range(0, len(todo), BATCH):
        batch = todo[bi:bi + BATCH]
        lst = "\n".join(f"{w} - {m}" for w, m in batch)
        text = _chat(PROMPT.format(words=lst))
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            print(f"  批 {bi // BATCH}: 无 JSON, 跳过")
            continue
        try:
            data = json.loads(m.group(0))
        except Exception:
            print(f"  批 {bi // BATCH}: 解析失败")
            continue
        for w, _m in batch:
            v = data.get(w)
            if v in ("C", "U", "B"):
                done[w] = v
        OUT.write_text(json.dumps({"countability": done}, ensure_ascii=False), encoding="utf-8")
        print(f"  批 {bi // BATCH}: 累计 {len(done)} | {len(batch) - sum(1 for w, _ in batch if data.get(w) in ('C','U','B'))} 个未回", flush=True)
        time.sleep(0.3)
    print(f"完成 {len(done)} 词")


if __name__ == "__main__":
    only = 0
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a.startswith("--only"):
            only = int(args[i + 1]) if "=" not in a and i + 1 < len(args) else int(a.split("=")[1])
    build(only=only)
