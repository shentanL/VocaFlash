# -*- coding: utf-8 -*-
import io, re
txt = io.open(r"frontend\assets\tutorials.js", encoding="utf-8").read()
iif = txt.find("(function () {")
blk = txt.find("/* ================= 带教模式")
state = {"depth": 0, "i": iif, "mode": None}

def scan_to(end):
    s = state
    while s["i"] < len(txt) and s["i"] < end:
        ch = txt[s["i"]]; nxt = txt[s["i"]+1] if s["i"]+1 < len(txt) else ""
        if s["mode"] == "str":
            if ch == "\\": s["i"] += 2; continue
            if ch in ('"', "'"): s["mode"] = None
            s["i"] += 1; continue
        if ch in ('"', "'"): s["mode"] = "str"; s["i"] += 1; continue
        if ch == "/" and nxt == "/":
            while s["i"] < len(txt) and txt[s["i"]] != "\n": s["i"] += 1
            continue
        if ch == "/" and nxt == "*":
            j = txt.find("*/", s["i"]); s["i"] = (j+2) if j >= 0 else len(txt); continue
        if ch == "{": s["depth"] += 1
        elif ch == "}": s["depth"] -= 1
        s["i"] += 1

for m in re.finditer(r"function (\w+)\(", txt[blk:]):
    pos = blk + m.start()
    scan_to(pos)
    print("depth=%d  %s" % (state["depth"], m.group(1)))
scan_to(len(txt))
print("final depth:", state["depth"])
