# -*- coding: utf-8 -*-
"""用 CLIP 给每张配图打分，判断「图是否真的表达了这个词」。

相比 tags（人工标注，有噪声）和 GLM-4V-Flash（判别力弱），
CLIP 是专门做图文匹配的双塔模型，能直接算语义相似度。

用法：
    --probe            测几张已知对错图，验证判别力
    --score-all        给全部实拍图打分，结果写 clip_score 列
    --prune 0.20       清掉分数低于阈值的图
"""
import argparse
import sqlite3
import sys
from pathlib import Path

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
IMG = ROOT / "static" / "wordimg"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASS = ("(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR "
        "((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))")

_model = None
_proc = None


def load():
    global _model, _proc
    if _model is None:
        print("加载 CLIP…")
        local = ROOT / "models" / "clip-vit-base-patch32"
        src = str(local) if local.exists() else "openai/clip-vit-base-patch32"
        _model = CLIPModel.from_pretrained(src, local_files_only=local.exists())
        _proc = CLIPProcessor.from_pretrained(src, local_files_only=local.exists())
        _model.eval()
        print("就绪")
    return _model, _proc


def score_image(path, word, meaning, extra=""):
    """返回 0-1 的匹配分。"""
    model, proc = load()
    # 中文释义对 CLIP 无用，只用英文词 + 可选英文场景描述
    texts = ["a photo of %s" % word,
             "a picture showing the meaning of %s" % word,
             "%s, %s" % (word, extra) if extra else word]
    try:
        img = Image.open(path).convert("RGB")
    except Exception:
        return None
    inputs = proc(text=texts, images=img, return_tensors="pt", padding=True,
                  truncation=True, max_length=77)
    with torch.no_grad():
        out = model(**inputs)
    probs = out.logits_per_image.softmax(dim=1)[0]
    return float(probs.max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--score-all", action="store_true")
    ap.add_argument("--prune", type=float, default=0)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    if args.probe:
        cases = [
            ("pants-wrong", IMG / "37853.jpg", "pants"),   # 已被替换，可能不存在
            ("sword-knife", IMG / "38893.jpg", "sword"),
            ("pavement", IMG / "37889.jpg", "pavement"),
            ("postage", IMG / "44016.jpg", "postage"),
        ]
        for name, p, w in cases:
            if not p.exists():
                print("%-14s 缺图" % name)
                continue
            s = score_image(p, w, "")
            print("%-14s %-10s score=%.4f" % (name, w, s or -1))
        return 0

    if args.score_all or args.prune:
        con = sqlite3.connect(DB, timeout=60)
        try:
            con.execute("ALTER TABLE words ADD COLUMN clip_score REAL")
        except Exception:
            pass
        con.commit()

        rows = con.execute(
            "SELECT id, word, meaning, image_url FROM words "
            "WHERE image_url IS NOT NULL AND image_url<>'' "
            "AND image_source IN ('pixabay','pixabay_search') AND " + PASS).fetchall()
        print("待打分:", len(rows))

        scores = []
        for i, (wid, w, m, u) in enumerate(rows, 1):
            p = IMG / (u or "").rsplit("/", 1)[-1]
            if not p.exists():
                continue
            s = score_image(p, w, m or "")
            if s is None:
                continue
            scores.append((wid, s))
            con.execute("UPDATE words SET clip_score=? WHERE id=?", (s, wid))
            if i % 200 == 0:
                con.commit()
                print("  %d/%d" % (i, len(rows)))
        con.commit()

        if scores:
            vals = sorted(s for _, s in scores)
            n = len(vals)
            print("\n分位数：")
            for pct in (5, 10, 20, 30, 50, 70, 90):
                print("  p%-3d = %.4f" % (pct, vals[min(n - 1, int(n * pct / 100))]))

        if args.prune:
            th = args.prune
            bad = [(wid, u) for (wid, w, m, u), (_, s) in
                   zip(rows, [(r[0], r[1]) for r in scores]) if s < th]
            print("\n低于 %.3f 的: %d 张" % (th, len(bad)))
            if args.apply:
                for wid, u in bad:
                    p = IMG / (u or "").rsplit("/", 1)[-1]
                    if p.exists():
                        try:
                            p.unlink()
                        except Exception:
                            pass
                    con.execute("""UPDATE words SET image_url=NULL, image_thumb=NULL,
                        image_tags=NULL, image_source=NULL, image_audit=NULL,
                        image_audit2=NULL, image_audit3=NULL, image_manual=NULL,
                        clip_score=NULL WHERE id=?""", (wid,))
                con.commit()
                print("已清图 %d 张" % len(bad))
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
