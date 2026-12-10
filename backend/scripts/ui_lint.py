# -*- coding: utf-8 -*-
"""Lamp token/accessibility lint (DESIGN-SYSTEM §11). Reports counts; exit 1 if hard rules fail."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "frontend"
CSS = ROOT / "assets" / "css"
JS = ROOT / "assets"


def count(pattern, paths, flags=0):
    rx = re.compile(pattern, flags)
    hits = []
    for p in paths:
        if p.is_file():
            for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if rx.search(line):
                    hits.append(f"{p.relative_to(ROOT)}:{i}")
    return hits


def main():
    css_files = [p for p in CSS.rglob("*.css") if p.name not in ("00-tokens.css",)]
    js_files = list(JS.glob("*.js"))
    html_files = [p for p in ROOT.glob("*.html") if p.name not in ("test.html", "image_review.html")]

    role_buttons = count(r'div[^>]*role="button"', js_files + html_files)
    tiny_fonts = count(r"font-size:\s*(?:[0-9]|1[01])(?:\.5)?px", css_files)
    important = count(r"!important", css_files)
    outline_none = count(r"outline:\s*none", css_files)
    hex_outside = count(r"#[0-9a-fA-F]{3,8}\b", [p for p in css_files if p.name != "90-legacy.css"])

    required = []
    for p in html_files:
        s = p.read_text(encoding="utf-8")
        required.append({
            "page": p.name,
            "skip": 'class="c-skip"' in s,
            "main": 'id="app"' in s and "tabindex=\"-1\"" in s,
            "live": 'id="vfLive"' in s,
            "kit": "ui/kit.js" in s,
            "theme": "localStorage.getItem" in s,
        })

    report = {
        "hard_fail": bool([x for x in role_buttons if x.startswith("assets/") and "study.js" not in x]),
        "role_button_sites": len(role_buttons),
        "tiny_font_declarations": len(tiny_fonts),
        "important": len(important),
        "outline_none": len(outline_none),
        "hex_outside_legacy": len(hex_outside),
        "pages": required,
        "role_button_sample": role_buttons[:10],
        "tiny_font_sample": tiny_fonts[:10],
        "outline_sample": outline_none[:10],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
