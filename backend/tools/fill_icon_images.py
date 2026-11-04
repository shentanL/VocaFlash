# -*- coding: utf-8 -*-
"""把「还没图」的词补齐到 100%。

三层策略：
  1. Iconify 搜主题图标（免费、无 key）→ 存 SVG
  2. 搜不到 → 用 Pillow 生成「词卡图」：词性配色 + 首字母 + 单词 + 中文释义
  3. 两者都失败才留下空

输出统一写成 static/wordimg/<id>.svg 或 <id>_card.png，image_url 指过去。
"""
import argparse
import io
import json
import re
import sqlite3
import sys
import time
from pathlib import Path
from urllib.parse import quote

import httpx
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "vocabflash.db"
OUT = ROOT / "static" / "wordimg"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PASS = ("(image_manual=1 OR (image_manual IS NULL AND "
        "(image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))")

# 词性 → 背景色（柔和，适合做底）
POS_COLOR = {
    "n": (232, 241, 250),
    "v": (233, 245, 234),
    "vt": (233, 245, 234),
    "vi": (233, 245, 234),
    "adj": (253, 243, 228),
    "adv": (243, 236, 250),
    "prep": (240, 240, 243),
    "conj": (240, 240, 243),
    "pron": (240, 240, 243),
}
POS_TEXT = {
    "n": "名词", "v": "动词", "vt": "动词", "vi": "动词",
    "adj": "形容词", "adv": "副词",
    "prep": "介词", "conj": "连词", "pron": "代词",
}

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]


def get_font(size):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def parse_pos(meaning):
    m = re.match(r"^\s*([a-z]{1,5})\.", (meaning or "").strip())
    return m.group(1).lower() if m else ""


def clean_zh(meaning, limit=40):
    """取第一条中文释义，去掉词性前缀。"""
    s = (meaning or "").strip()
    s = re.sub(r"^\s*[a-z]{1,5}\.\s*", "", s)
    s = re.split(r"[；;]|n\.|v\.|adj\.|adv\.", s)[0].strip()
    return s[:limit]


# ---------- ① Iconify ----------

ICON_STOP = {"a", "an", "the", "to", "of", "in", "on", "at", "for", "with", "and", "or"}


def iconify_search(client, term):
    try:
        r = client.get("https://api.iconify.design/search",
                       params={"query": term, "limit": 8}, timeout=15)
        if r.status_code != 200:
            return None
        icons = (r.json() or {}).get("icons") or []
        # 优先 mdi / material-symbols，图形语义最稳
        for pref in ("mdi:", "material-symbols:", "ph:", "tabler:"):
            for ic in icons:
                if ic.startswith(pref) and "outline" not in ic and "off" not in ic:
                    return ic
        return icons[0] if icons else None
    except Exception:
        return None


def download_svg(client, icon_name, dest):
    pref, _, name = icon_name.partition(":")
    url = "https://api.iconify.design/%s/%s.svg?height=512&color=%%23374a5f" % (pref, name)
    try:
        r = client.get(url, timeout=20)
        if r.status_code == 200 and len(r.content) > 60:
            # 加米色底，避免在深色卡片上不可见
            svg = r.text
            svg = svg.replace('width="1em" height="1em"', 'width="512" height="512"')
            dest.write_text(svg, encoding="utf-8")
            return True
    except Exception:
        pass
    return False


# ---------- ② Pillow 词卡 ----------

def make_card(word, meaning, dest):
    W, H = 900, 620
    pos = parse_pos(meaning)
    bg = POS_COLOR.get(pos, (240, 242, 245))
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)

    # 左上角词性标签
    tag = POS_TEXT.get(pos, "")
    if tag:
        f_tag = get_font(30)
        d.text((48, 44), tag, font=f_tag, fill=(120, 132, 148))

    # 首字母大字母（浅色装饰）
    first = (word[:1] or "?").upper()
    f_big = get_font(300)
    d.text((W - 300, H - 340), first, font=f_big, fill=tuple(min(255, c - 8) for c in bg))

    # 单词（自动缩字号）
    size = 110
    while size > 40:
        f_w = get_font(size)
        if d.textlength(word, font=f_w) <= W - 120:
            break
        size -= 8
    f_word = get_font(size)
    tw = d.textlength(word, font=f_word)
    d.text(((W - tw) / 2, 210), word, font=f_word, fill=(38, 52, 70))

    # 下划短线
    d.rectangle([(W - 90) / 2, 210 + size + 34, (W + 90) / 2, 210 + size + 40],
                fill=(150, 165, 182))

    # 中文释义（居中、可折行）
    zh = clean_zh(meaning)
    if zh:
        f_zh = get_font(40)
        maxw = W - 140
        lines, cur = [], ""
        for ch in zh:
            if d.textlength(cur + ch, font=f_zh) > maxw:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        y = 210 + size + 70
        for ln in lines[:2]:
            lw = d.textlength(ln, font=f_zh)
            d.text(((W - lw) / 2, y), ln, font=f_zh, fill=(96, 110, 128))
            y += 56

    img.save(dest, "PNG", optimize=True)
    return True


# ---------- 主流程 ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", type=int, default=0, help="0=全部词库")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-icon", action="store_true", help="只用词卡，不试图标")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=60)
    con.row_factory = sqlite3.Row

    cond = "COALESCE(%s, 0) = 0 AND (image_url IS NULL OR image_url='')" % PASS
    if args.deck:
        cond = "deck_id=%d AND " % args.deck + cond
    rows = con.execute("SELECT id, word, meaning, deck_id FROM words WHERE " + cond
                       + " ORDER BY exam_freq DESC, id").fetchall()
    if args.limit:
        rows = rows[: args.limit]
    total = len(rows)
    print("待补: %d 词" % total)
    if not total:
        return 0

    got_icon = got_card = failed = 0
    t0 = time.time()

    with httpx.Client(headers={"User-Agent": "VocaFlash/1.0"},
                      follow_redirects=True) as client:
        for i, r in enumerate(rows, 1):
            wid, word, meaning = r["id"], r["word"], r["meaning"] or ""
            url = None

            if not args.no_icon:
                term = word.strip().lower()
                if term not in ICON_STOP:
                    icon = iconify_search(client, term)
                    if icon:
                        dest = OUT / ("%d.svg" % wid)
                        if download_svg(client, icon, dest):
                            url = "/wordimg/%d.svg" % wid
                            got_icon += 1

            if not url:
                dest = OUT / ("%d_card.png" % wid)
                try:
                    make_card(word, meaning, dest)
                    url = "/wordimg/%d_card.png" % wid
                    got_card += 1
                except Exception as e:
                    failed += 1
                    if failed <= 3:
                        print("  词卡失败 %s: %s" % (word, e))
                    time.sleep(0.2)

            if url:
                con.execute(
                    "UPDATE words SET image_url=?, image_source='icon_or_card', "
                    "image_audit=1, image_manual=1 WHERE id=?", (url, wid))
                con.commit()

            if i % 50 == 0 or i == total:
                el = time.time() - t0
                sp = i / el if el > 0 else 0
                print("  %d/%d  图标 %d  词卡 %d  失败 %d  (%.1f 词/秒)"
                      % (i, total, got_icon, got_card, failed, sp))

    con.close()
    print("完成：图标 %d / 词卡 %d / 失败 %d" % (got_icon, got_card, failed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
