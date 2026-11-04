# -*- coding: utf-8 -*-
"""选取 20 个真实词汇并生成候选（不调用任何外部 API）。

- 有现存图片的词 → real_photo 候选（复制到 pipeline/candidates/real/，算 sha256）
- 无图/抽象/功能词 → 用项目既有 make_card 本地渲染 → programmatic_card 候选
- AI 生图只产出 prompt 规格（无 provider，标记 blocked）
"""
import hashlib
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPE = ROOT / "pipeline"
DEV = PIPE / "dev.db"
PROD = ROOT / "backend" / "vocabflash.db"
IMG = ROOT / "backend" / "static" / "wordimg"
OUT_REAL = PIPE / "candidates" / "real"
OUT_CARD = PIPE / "candidates" / "card"
for d in (OUT_REAL, OUT_CARD, PIPE / "logs"):
    d.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(ROOT / "backend" / "tools"))
from fill_icon_images import make_card  # 项目既有渲染器，纯本地 PIL

CASES = [
    ("concrete_noun", 35532), ("concrete_noun", 35831), ("concrete_noun", 39129),
    ("verb", 35320), ("verb", 35795), ("verb", 36041),
    ("adjective", 35494), ("adjective", 35817), ("adjective", 39020),
    ("abstract", 35321), ("abstract", 36753), ("abstract", 37771), ("abstract", 36189),
    ("polysemous", 35664), ("polysemous", 37352), ("polysemous", 35964),
    ("function", 35467), ("function", 35739), ("function", 37058), ("function", 39171),
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    dev = sqlite3.connect(f"file:{DEV}?mode=ro", uri=True)
    prod = sqlite3.connect(f"file:{PROD}?mode=ro", uri=True)
    cases, candidates = [], []
    for i, (cat, rid) in enumerate(CASES, start=1):
        w = prod.execute("SELECT id,word,meaning,image_url,image_source FROM words WHERE id=?", (rid,)).fetchone()
        if not w:
            raise SystemExit(f"record {rid} missing")
        sid, word_id = dev.execute(
            "SELECT sense_id, word_id FROM senses WHERE record_id=?", (rid,)).fetchone()
        case = {"case_id": f"C{i:02d}", "category": cat, "record_id": rid, "word_id": f"W{word_id:06d}",
                "sense_id": sid, "word": w[1], "meaning": w[2],
                "image_url": w[3], "image_source": w[4]}
        cases.append(case)

        existing = IMG / (w[3].rsplit("/", 1)[-1]) if w[3] else None
        if existing and existing.exists():
            dst = OUT_REAL / f"{case['case_id']}_{existing.name}"
            if not dst.exists():
                shutil.copy2(existing, dst)
            candidates.append({"candidate_id": f"CAN-{case['case_id']}-REAL", **{k: case[k] for k in
                                ("case_id", "word", "word_id", "sense_id", "category")},
                               "asset_type": "real_photo", "file_path": str(dst.relative_to(ROOT)),
                               "sha256": sha256_file(dst), "bytes": dst.stat().st_size,
                               "source": "existing_wordimg", "source_url": "", "blocked": False})
        else:
            dst = OUT_CARD / f"{case['case_id']}_{w[1]}.png"
            if not dst.exists():
                make_card(w[1], w[2], str(dst))
            candidates.append({"candidate_id": f"CAN-{case['case_id']}-CARD", **{k: case[k] for k in
                                ("case_id", "word", "word_id", "sense_id", "category")},
                               "asset_type": "programmatic_card", "file_path": str(dst.relative_to(ROOT)),
                               "sha256": sha256_file(dst), "bytes": dst.stat().st_size,
                               "source": "local_card_render", "blocked": False})

    # AI 生图规格：本轮无 provider，只产出任务，不生成文件
    ai_specs = []
    for case in cases:
        if case["category"] in ("abstract", "function") and not case["image_url"]:
            ai_specs.append({"case_id": case["case_id"], "word": case["word"],
                             "sense_id": case["sense_id"],
                             "prompt_en": f"A clear single-concept illustration for the English word '{case['word']}'",
                             "status": "BLOCKED", "reason": "no AI image provider configured"})

    prod.close(); dev.close()
    json.dump(cases, open(PIPE / "cases.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(candidates, open(PIPE / "candidates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ai_specs, open(PIPE / "ai_tasks.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"cases={len(cases)} candidates={len(candidates)} ai_tasks={len(ai_specs)}")
    for c in candidates:
        print(f"  {c['candidate_id']:22s} {c['word']:10s} {c['asset_type']:18s} {c['bytes']:>8d}B {c['sha256'][:12]}")


if __name__ == "__main__":
    main()
