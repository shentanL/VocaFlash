# -*- coding: utf-8 -*-
"""构建 VocaFlash 内置三档词库（并集策略：完整考纲 + 丰富例句）。

主源: KyleBing/english-vocabulary (json-sentence, MIT) —— 带例句/英美音标/词性
补源: mahavivo/english-wordlists —— 权威考纲词表（中考/CET4 大纲）

  中考:    ChuZhong_2/3 + 中考英语词汇表.txt
  专升本:  GaoZhong_2/3  (高考考纲 ≈ 专升本考纲, 已覆盖高中纯词表 96%)
  四级:    CET4_1/2/3 + CET4_edited.txt (官方大纲 4615 词)

输出: app/data/vocab_<level>.json, 统一格式:
  {word, phonetic, meaning, example, example_cn}
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp"
OUT = BASE.parent / "app" / "data"
OUT.mkdir(parents=True, exist_ok=True)

LEVELS = {
    "zhongkao": {
        "kb": ["ChuZhong_2.json", "ChuZhong_3.json"],
        "maha": "中考英语词汇表.txt",
    },
    "zhuanshengben": {
        "kb": ["GaoZhong_2.json", "GaoZhong_3.json"],
        "maha": None,
    },
    "cet4": {
        "kb": ["CET4_1.json", "CET4_2.json", "CET4_3.json"],
        "maha": "CET4_edited.txt",
    },
}

# mahavivo 词表解析：word [phonetic] pos. meaning（word 可能含 (变体)，音标可能多个）
_MAHA_LINE = re.compile(
    r"^([A-Za-z][A-Za-z'\-]*(?:\s*\([^)]*\))?)\s*"
    r"(?:\[([^\]]*)\])?\s*(.*)$"
)


def clean_phonetic(p: str) -> str:
    if not p:
        return ""
    # 多个音标取第一个（去括号内容如 [ə, eɪ(ən)] -> ə）
    p = p.split(",")[0].strip()
    p = re.sub(r"[()]", "", p)
    return re.sub(r"\s+", " ", p.strip())


def parse_kb(e: dict) -> dict | None:
    word = (e.get("word") or "").strip()
    if not word or not re.fullmatch(r"[A-Za-z][A-Za-z'-]*", word):
        return None
    phonetic = clean_phonetic(e.get("uk") or e.get("us") or "")
    trans = e.get("translations") or []
    parts = []
    for t in trans:
        txt = (t.get("translation") or "").strip()
        typ = (t.get("type") or "").strip()
        if not txt:
            continue
        parts.append(f"{typ}. {txt}" if typ else txt)
    meaning = "；".join(parts) if parts else ""
    sent = e.get("sentences") or []
    example = (sent[0].get("sentence") or "").strip() if sent else ""
    example_cn = (sent[0].get("translation") or "").strip() if sent else ""
    if not meaning:
        return None
    return {"word": word, "phonetic": phonetic, "meaning": meaning,
            "example": example, "example_cn": example_cn}


def parse_maha_line(line: str) -> dict | None:
    """mahavivo 考纲词表行 -> {word, phonetic, meaning}"""
    line = line.strip()
    if not line:
        return None
    # 跳过标题/分节行
    if line.startswith("大学英语") or line.startswith("(共") or re.fullmatch(r"[A-Z]", line):
        return None
    m = _MAHA_LINE.match(line)
    if not m:
        return None
    word = m.group(1).split("(")[0].strip().lower()
    if not word or not re.fullmatch(r"[a-z][a-z'-]*", word):
        return None
    meaning = (m.group(3) or "").strip()
    if not meaning:
        return None
    return {"word": word, "phonetic": clean_phonetic(m.group(2) or ""), "meaning": meaning,
            "example": "", "example_cn": ""}


def build(level: str) -> list[dict]:
    cfg = LEVELS[level]
    out: list[dict] = []
    seen: set[str] = set()

    # 主源：KyleBing（带例句）
    for fn in cfg["kb"]:
        data = json.loads((TMP / fn).read_text(encoding="utf-8"))
        for e in data:
            item = parse_kb(e)
            if item is None:
                continue
            w = item["word"].lower()
            if w in seen:
                continue
            seen.add(w)
            out.append(item)

    # 补源：mahavivo 考纲词表（只补主源缺的词）
    if cfg.get("maha"):
        path = TMP / cfg["maha"]
        if path.exists():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                item = parse_maha_line(line)
                if item is None:
                    continue
                w = item["word"]
                if w in seen:
                    continue
                seen.add(w)
                # 若其他 KyleBing 词书有完整词条（含例句），优先复用
                full = KB_INDEX.get(w)
                out.append(full if full else item)
    return out


def _build_kb_index() -> dict[str, dict]:
    """全部 KyleBing 词书 -> {word: 完整词条}，用于补源词复用例句。"""
    idx: dict[str, dict] = {}
    for cfg in LEVELS.values():
        for fn in cfg["kb"]:
            data = json.loads((TMP / fn).read_text(encoding="utf-8"))
            for e in data:
                item = parse_kb(e)
                if item is None:
                    continue
                w = item["word"].lower()
                if w not in idx:
                    idx[w] = item
    return idx


KB_INDEX = _build_kb_index()


if __name__ == "__main__":
    for level in LEVELS:
        items = build(level)
        target = OUT / f"vocab_{level}.json"
        target.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        no_phon = sum(1 for i in items if not i["phonetic"])
        no_ex = sum(1 for i in items if not i["example"])
        print(f"{level}: {len(items)} 词 | 无音标 {no_phon} | 无例句 {no_ex} | -> {target.name}")
