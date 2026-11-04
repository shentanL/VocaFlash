# -*- coding: utf-8 -*-
"""有道 jsonapi 批量抓核心 500 固定搭配的双语例句 + 同义词(httpx 无反爬, 增量断点)。"""
import json, time
from pathlib import Path
import httpx

BASE = Path(__file__).resolve().parent.parent
core = json.load(open(BASE / "app" / "data" / "phrase_core500.json", encoding="utf-8"))
OUT = BASE / "app" / "data" / "phrase_examples_yd.json"

done = {}
if OUT.exists():
    done = json.load(open(OUT, encoding="utf-8"))

def fetch(ph):
    r = httpx.get("https://dict.youdao.com/jsonapi", params={"q": ph},
                  headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    d = r.json()
    bs = d.get("blng_sents_part", {}).get("sentence-pair", []) or []
    examples = []
    for x in bs:
        en = (x.get("sentence") or "").strip()
        cn = (x.get("sentence-translation") or "").strip()
        if en and cn:
            examples.append({"en": en, "cn": cn})
    syno = d.get("syno", {})
    synonyms = []
    if isinstance(syno, dict):
        for grp in syno.get("synos", []) or []:
            if isinstance(grp, dict):
                inner = grp.get("syno", {}) or {}
                for w in inner.get("ws", []) or []:
                    word = (w.get("w") or "") if isinstance(w, dict) else str(w)
                    if word and word.lower() != ph.lower():
                        synonyms.append(word)
    return {"examples": examples, "synonyms": synonyms[:20]}

for i, it in enumerate(core):
    ph = it["phrase"]
    if ph in done:
        continue
    for attempt in range(3):
        try:
            done[ph] = fetch(ph)
            break
        except Exception as e:
            if attempt == 2:
                done[ph] = {"error": str(e)[:80]}
            else:
                time.sleep(1)
    if (i + 1) % 50 == 0:
        json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        ok = sum(1 for v in done.values() if isinstance(v, dict) and v.get("examples"))
        print(f"进度 {len(done)}/{len(core)} (有例句 {ok})", flush=True)

json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ok = sum(1 for v in done.values() if isinstance(v, dict) and v.get("examples"))
print(f"完成, 共 {len(done)} 条, 有例句 {ok}", flush=True)
