# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/static/assets/tutorials.js?v=20260818g").read().decode("utf-8")
idx = 0
while True:
    i = d.find("hlEn", idx)
    if i < 0:
        break
    print("at", i, ":", repr(d[i-70:i+50]))
    idx = i + 1
