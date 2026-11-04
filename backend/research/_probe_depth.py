# -*- coding: utf-8 -*-
import io
txt = io.open(r"frontend\assets\tutorials.js", encoding="utf-8").read()
# 从 IIFE 开始逐字符统计 {} 深度（忽略字符串/注释）
depth = 0
iif = txt.find("(function () {")
def scan(start, end, label):
    global depth
    depth = 0
    i = start
    n = len(txt)
    mode = None  # None, 'str', 'tpl'
    while i < n and i < end:
        ch = txt[i]
        nxt = txt[i+1] if i+1 < n else ""
        if mode == "str":
            if ch == "\\": i += 2; continue
            if ch == '"' or ch == "'": mode = None
            i += 1; continue
        if ch in ('"', "'"):
            mode = "str"; i += 1; continue
        if ch == "/" and nxt == "/":
            while i < n and txt[i] != "\n": i += 1
            continue
        if ch == "/" and nxt == "*":
            j = txt.find("*/", i)
            i = (j + 2) if j >= 0 else n
            continue
        if ch == "{": depth += 1
        elif ch == "}": depth -= 1
        i += 1
    return depth

d_hl = txt.find("function hlEn")
d_coach = txt.find("function coachExample")
print("depth at hlEn def:", scan(iif, d_hl, "hl"))
print("depth at coachExample:", scan(iif, d_coach, "coach"))
print("depth at end:", scan(iif, len(txt), "end"))
