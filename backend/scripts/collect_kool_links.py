# -*- coding: utf-8 -*-
"""收集新东方在线专升本真题列表页的英语真题链接（curl 抓取，防反爬）。
输出: scripts/tmp/kool_english_links.json
"""
import json
import re
import subprocess
import time
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0"
TMP = Path(__file__).resolve().parent / "tmp"
OUT = TMP / "kool_english_links.json"

# 英语相关关键词（排除其他科目）
EN_KW = ["英语", "English", "完形", "阅读", "词汇", "语法", "作文", "翻译"]
OTHER_KW = ["语文", "数学", "计算机", "管理学", "管理", "教育理论", "政治", "医学",
            "法学", "经济学", "生理", "病理", "美术", "艺术", "音乐", "体育",
            "心理学", "化学", "物理", "生物", "C语言", "遗传学", "金融", "人力",
            "国际贸易", "基础与程序", "建筑", "会计", "电子", "机械"]


def is_english(title: str) -> bool:
    if not any(k in title for k in EN_KW):
        return False
    if any(k in title for k in OTHER_KW):
        return False
    return True


def main():
    links: dict[str, str] = {}
    for p in range(2, 19):
        path = TMP / "kool" / f"list_{p}.html"
        if not path.exists():
            continue
        raw = path.read_text(encoding="utf-8", errors="replace")
        for u, t in re.findall(r'href="(https://english\.koolearn\.com/\d{8}/\d+\.html)"[^>]*>([^<]{4,60})', raw):
            title = t.strip()
            if title and title not in links.values() and is_english(title):
                links[u] = title
    # 去重（标题不同但 URL 相同的情况保留首次）
    uniq = {}
    for u, t in links.items():
        if t not in uniq.values():
            uniq[u] = t
    OUT.write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"英语真题 {len(uniq)} 篇 -> {OUT.name}")
    for u, t in list(uniq.items())[:40]:
        print(" ", t[:55], "->", u[-12:])


if __name__ == "__main__":
    main()
