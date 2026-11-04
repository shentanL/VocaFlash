# -*- coding: utf-8 -*-
import io
txt = io.open(r"frontend\assets\tutorials.js", encoding="utf-8").read()
depth = 0
iif = txt.find("(function () {")
def depth_at(pos):
    d = 0; i = iif; n = len(txt); mode = None
    while i < n and i < pos:
        ch = txt[i]; nxt = txt[i+1] if i+1 < n else ""
        if mode == "str":
            if ch == "\\": i += 2; continue
            if ch in ('"', "'"): mode = None
            i += 1; continue
        if ch in ('"', "'"): mode = "str"; i += 1; continue
        if ch == "/" and nxt == "/":
            while i < n and txt[i] != "\n": i += 1
            continue
        if ch == "/" and nxt == "*":
            j = txt.find("*/", i); i = (j+2) if j >= 0 else n; continue
        if ch == "{": d += 1
        elif ch == "}": d -= 1
        i += 1
    return d
for name in ["function isDone", "function normFill", "function hlEn", "function coachExample", "function renderCoachStep", "function coachProduce", "function coachFollow"]:
    p = txt.find(name)
    print(name, "-> depth", depth_at(p) if p >= 0 else "NOT FOUND")
