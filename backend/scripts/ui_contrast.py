# -*- coding: utf-8 -*-
"""Lamp token contrast gate (DESIGN-SYSTEM §11). Fails if any pair < 4.5."""
from __future__ import annotations

import json
import sys

THEMES = {
    "dark": dict(bg="#0c0e13", s1="#12151c", s2="#181c25", s3="#20242f",
                 text="#e8ebf2", text2="#a9b1c3", text3="#8891a8",
                 accent="#f0b445", accent_text="#f0b445", accent_ink="#1a1204",
                 border_input="#69728a"),
    "sakura": dict(bg="#fdf8f9", s1="#ffffff", s2="#fff5f7", s3="#fbe9ee",
                   text="#2c1c23", text2="#5a424d", text3="#6b525e",
                   accent="#c05075", accent_text="#a63f64", accent_ink="#ffffff",
                   border_input="#a98393"),
    "tech": dict(bg="#f5f8fc", s1="#ffffff", s2="#eff6fe", s3="#e3eefa",
                 text="#0d1a26", text2="#425e70", text3="#516b7d",
                 accent="#0c7788", accent_text="#0a6676", accent_ink="#ffffff",
                 border_input="#7a93ab"),
    "gold": dict(bg="#1a1012", s1="#241619", s2="#2e1e22", s3="#38262a",
                 text="#f5e4e6", text2="#d4b0b5", text3="#b08a90",
                 accent="#e8a0a6", accent_text="#e8a0a6", accent_ink="#2b1418",
                 border_input="#8a6a70"),
}


def lum(h):
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return round((max(la, lb) + .05) / (min(la, lb) + .05), 2)


def main():
    out, fails = {}, []
    for name, t in THEMES.items():
        rows = {}
        for fg in ("text", "text2", "text3", "accent_text"):
            for bg in ("bg", "s1", "s2", "s3"):
                r = ratio(t[fg], t[bg])
                rows[f"{fg}/{bg}"] = r
                if r < 4.5:
                    fails.append([name, fg, bg, r])
        for pair in (("accent_ink", "accent"), ("border_input", "s1")):
            r = ratio(t[pair[0]], t[pair[1]])
            rows[f"{pair[0]}/{pair[1]}"] = r
            if r < (4.5 if pair[0] == "accent_ink" else 3.0):
                fails.append([name, pair[0], pair[1], r])
        out[name] = rows
    report = {"themes": out, "failures": fails, "status": "PASS" if not fails else "FAIL"}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
