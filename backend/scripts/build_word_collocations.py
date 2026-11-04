# -*- coding: utf-8 -*-
"""构建"单词 → 高频词组"搭配库 word_collocations.json(2026-09 内容升级)。

数据源:
  1. KyleBing/english-vocabulary json(初中/高中/CET4 三册, MIT)——
     每词自带 phrases[{phrase, translation}], 量全(54k 词), 本库词库主源同源
  2. zsb_phrases.json(1365 条真题词组, 已入库) —— 反挂到主词, 标 src=真题(出现概率最硬)

输出: app/data/word_collocations.json
  {"updated": "...", "words": n, "with_phrases": n, "map": {word_lower: [{p, m, src}]}}
  src: "真题" 或 "常考"; 真题词组置顶。

用法: python scripts/build_word_collocations.py [--download]   (首次/刷新需 --download)
"""
import json
import re
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"
TMP = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--tmp" else None
KB = {
    # level -> (url_slug, local_cache)
    "zhongkao": ("1-%E5%88%9D%E4%B8%AD-%E9%A1%BA%E5%BA%8F.json", "kb_chuzhong.json"),
    "zhuanshengben": ("2-%E9%AB%98%E4%B8%AD-%E9%A1%BA%E5%BA%8F.json", "kb_gaozhong.json"),
    "cet4": ("3-CET4-%E9%A1%BA%E5%BA%8F.json", "kb_cet4.json"),
}
RAW = "https://raw.githubusercontent.com/KyleBing/english-vocabulary/master/json/{}"


def fetch(slug: str, cache: str, download: bool):
    """下载 KyleBing json 到 backend/tmp 缓存; 命中缓存不重下。"""
    cache_p = BASE / "tmp" / cache
    if cache_p.exists() and not download:
        return json.loads(cache_p.read_text(encoding="utf-8"))
    import httpx
    cache_p.parent.mkdir(exist_ok=True)
    print(f"  下载 {slug} ...")
    r = httpx.get(RAW.format(slug), timeout=180, follow_redirects=True)
    r.raise_for_status()
    data = r.json()
    cache_p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print(f"  完成 {len(data)} 词条 -> tmp/{cache}")
    return data


def main():
    download = "--download" in sys.argv
    print("== 1/4 拉取 KyleBing 三册(缓存到 backend/tmp) ==")
    kb_map = defaultdict(list)  # word_lower -> [{p, m}]
    for level, (slug, cache) in KB.items():
        data = fetch(slug, cache, download)
        n_ph = 0
        for it in data:
            word = (it.get("word") or "").strip().lower()
            if not word or not re.fullmatch(r"[a-z][a-z'-]*", word):
                continue
            for ph in it.get("phrases") or []:
                p = (ph.get("phrase") or "").strip()
                m = (ph.get("translation") or "").strip()
                if not p or not m:
                    continue
                kb_map[word].append({"p": p, "m": m, "src": "常考"})
                n_ph += 1
        print(f"  {level}: {len([w for w in kb_map])} 词索引, 词组 {n_ph}")

    print("== 2/4 真题词组反挂(1365 条) ==")
    zsb = json.loads((DATA / "zsb_phrases.json").read_text(encoding="utf-8"))
    db = sqlite3.connect(BASE / "vocabflash.db")
    words = [r[0] for r in db.execute("SELECT word FROM words")]
    wordset = set(w.lower() for w in words)
    FUNC = set("a an the to of for on in at by with from into onto about as if or and but so be is are was were do does did done not no yes it its this that these those i you he she we they my your his her their our me him us them".split())

    def stem_ok(t: str, b: str) -> bool:
        t = t.lower().rstrip("'")
        b = b.lower()
        if t == b:
            return True
        for suf in ("ing", "ed", "es", "s", "d"):
            if len(t) > len(suf) and t.endswith(suf) and t[:len(t) - len(suf)] == b:
                return True
        if t.endswith("ying") and t[:-4] + "y" == b:
            return True
        if t.endswith("ied") and t[:-3] + "y" == b:
            return True
        if b.endswith("e") and t == b + "ing":
            return True
        return False

    def toks(s):
        return re.findall(r"[a-z][a-z'-]*", (s or "").lower())

    zsb_hits = defaultdict(list)
    for it in zsb:
        p, m = (it.get("phrase") or "").strip(), (it.get("meaning") or "").strip()
        if not p or not m:
            continue
        ts = toks(p)
        cands = [t for t in ts if t in wordset and t not in FUNC]
        if not cands:
            cands = [t for t in ts if t not in FUNC and any(stem_ok(t, b) for b in wordset)]
        if not cands:
            continue
        main = max(cands, key=len)
        zsb_hits[main].append({"p": p, "m": m, "src": "真题"})
    print(f"  真题词组反挂: {len(zsb_hits)} 词")

    print("== 3/4 合并 + 过滤 ==")
    out = defaultdict(list)
    for w, items in zsb_hits.items():       # 真题优先入列
        out[w].extend(items)
    for w, items in kb_map.items():          # KyleBing 追加
        out[w].extend(items)

    def clean(wl: str, items: list) -> list:
        seen, keep = set(), []
        for it in items:
            p, m = it["p"], it["m"]
            # 过滤: 超长/过短/无字母/纯标点/明显"例句化"(含句末标点)
            if len(p) < 2 or len(p) > 48 or not re.search(r"[a-z]", p) or re.search(r"[.!?,;:]$", p):
                continue
            if len(m) < 2 or len(m) > 60:
                continue
            key = p.lower().strip()
            if key in seen:
                continue
            seen.add(key)
            keep.append({"p": p, "m": m, "src": it["src"]})
            if len(keep) >= 10:               # 每词封顶 10 条
                break
        return keep

    final = {}
    n_ph_total = 0
    for wl in sorted(out):
        items = clean(wl, out[wl])
        if items:
            final[wl] = items
            n_ph_total += len(items)

    print(f"== 4/4 落盘 app/data/word_collocations.json ==")
    doc = {"updated": time.strftime("%Y-%m-%d"), "words": len(final),
           "total_phrases": n_ph_total, "map": final}
    (DATA / "word_collocations.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    print(f"  词数(有搭配): {len(final)} | 词组总数: {n_ph_total}")

    # 覆盖率(按词库)
    for key in ("zhongkao", "zhuanshengben", "cet4"):
        did = db.execute("SELECT id FROM decks WHERE key=?", (key,)).fetchone()[0]
        ws = [r[0].lower() for r in db.execute(
            "SELECT word FROM words WHERE deck_id=?", (did,))]
        cov = sum(1 for w in ws if w in final)
        src_mix = defaultdict(int)
        for w in ws:
            if w in final:
                for it in final[w]:
                    src_mix[it["src"]] += 1
        print(f"  {key}: {cov}/{len(ws)} = {cov/len(ws)*100:.0f}% | 词组条数 {sum(len(final[w]) for w in ws if w in final)} (真题 {src_mix.get('真题',0)} / 常考 {src_mix.get('常考',0)})")

    for w in ("abuse", "decide", "apply", "advantage", "attention"):
        if w in final:
            print(f"  样例 {w}:", [(x['p'], x['m'], x['src']) for x in final[w]][:5])


if __name__ == "__main__":
    main()
