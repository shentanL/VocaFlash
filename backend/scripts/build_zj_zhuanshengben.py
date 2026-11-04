# -*- coding: utf-8 -*-
"""浙江专升本词库重建：现有词库 + 浙江省大学英语三级考试大纲词汇表（真实考纲词）合并。

三级词表来源: http://swyt.sanweiyiti.org/ShowYuanDi.asp?YDId=30/31/32/36/37
（浙江省大学英语三级考试大纲词汇表 A / F-L / M-Q / S-T / U-Z 段，逐页提取）
提取脚本: scripts/tmp/zjcet3_vocab/extract2.py -> zjcet3_words.json（未入库，可重新抓取）

策略:
  1) 保留现有词库（KyleBing 高考词表，带音标/例句/记忆法）全部词条
  2) 把三级考纲里有、现有词库没有的词补进来（优先复用四级/中考库的完整词条）
  3) OCR 明显错词经校正表还原；仍无法确认的词跳过（不污染词库）
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp" / "zjcet3_vocab"
OUT = BASE.parent / "app" / "data"

S3_FILE = TMP / "zjcet3_words.json"

# 优朗站 OCR 明显错词 -> 正确拼写
CORRECT = {
    "appetile": "appetite", "appolication": "application", "aprtment": "apartment",
    "asin": "asian", "assostance": "assistance", "alds": "aids",
    "fieree": "fierce", "folloowing": "following", "furnaiture": "furniture",
    "generathor": "generator", "manificent": "magnificent", "machineery": "machinery",
    "nealy": "nearly", "nonsence": "nonsense", "negotite": "negotiate",
    "nnarrow": "narrow", "offi8cial": "official", "obsetver": "observer",
    "perhalps": "perhaps", "prescrible": "prescribe", "manufucture": "manufacture",
    "millitary": "military", "modes": "modest", "nobbdy": "nobody",
    "neverthless": "nevertheless", "ovebight": "overnight", "painte": "painter",
    "nealy": "nearly", "negotite": "negotiate", "appolication": "application",
    "hosework": "housework", "iam": "im", "ideantify": "identify", "illusttrate": "illustrate",
    "institude": "institute", "intial": "initial", "lauch": "launch", "lillow": "pillow",
    "limitied": "limited", "met": "meet", "nitice": "notice", "overbight": "overnight",
    "practive": "practice", "pronoum": "pronoun", "pround": "proud", "sightseeiing": "sightseeing",
    "skatch": "sketch", "soilid": "solid", "spilit": "split", "sportman": "sportsman",
    "survet": "survey", "unly": "ugly", "vehice": "vehicle", "vistible": "visible",
    "vistor": "visitor", "vqanish": "vanish", "waman": "woman", "wuld": "would",
}


def variants(word: str) -> list[str]:
    """展开 (…) 变体：afterward(s) -> afterward/afterwards；analyze(-yse) -> analyze/analyse。"""
    w = word.strip().lower()
    out = [w]
    m = re.fullmatch(r"([a-z]+)\(([^)]*)\)", w)
    if m:
        base, alt = m.group(1), m.group(2).lstrip("-")
        out.append(base)
        if alt:
            out.append(base + alt)
    return out


def build():
    zsb = json.loads((OUT / "vocab_zhuanshengben.json").read_text(encoding="utf-8"))
    zk = json.loads((OUT / "vocab_zhongkao.json").read_text(encoding="utf-8"))
    cet = json.loads((OUT / "vocab_cet4.json").read_text(encoding="utf-8"))

    base = {x["word"].lower(): x for x in zsb}
    universe = {}
    for x in list(zk) + list(cet):
        universe.setdefault(x["word"].lower(), x)

    s3 = json.loads(S3_FILE.read_text(encoding="utf-8")) if S3_FILE.exists() else []
    print(f"三级词表: {len(s3)} 条")

    added, skipped = [], []
    for item in s3:
        w = item["word"].strip().lower()
        cands = variants(w)
        if any(c in base for c in cands):
            continue  # 变体词已在词库中，避免重复
        found = None
        for cand in cands:
            if cand in universe:
                found = universe[cand]
                break
        if found is None:
            fixed = CORRECT.get(w)
            if fixed:
                cands2 = variants(fixed)
                if any(c in base for c in cands2):
                    continue
                for cand in cands2:
                    if cand in universe:
                        found = universe[cand]
                        break
        if found is None:
            skipped.append(w)
            continue
        entry = {k: found.get(k, "") for k in ("word", "phonetic", "meaning", "example", "example_cn")}
        if found.get("mnemonic"):
            entry["mnemonic"] = found["mnemonic"]
        base[w] = entry
        added.append(w)

    # 按字母序输出（与原库风格一致）
    merged = sorted(base.values(), key=lambda x: x["word"].lower())
    target = OUT / "vocab_zhuanshengben.json"
    target.write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"原词库: {len(zsb)} -> 新词库: {len(merged)}")
    print(f"新增三级考纲词: {len(added)}")
    print(f"跳过(未确认): {len(skipped)} -> {sorted(skipped)}")
    return len(merged)


if __name__ == "__main__":
    build()
