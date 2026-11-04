# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/static/assets/tutorials.js?v=20260818g").read().decode("utf-8")
lines = d.split("\n")
# 找到 launchCoach(d) 调用行和 coach 块开头
for i, ln in enumerate(lines):
    if "launchCoach(d)" in ln or "let coach = null" in ln:
        print("line", i+1, ":", repr(ln))
