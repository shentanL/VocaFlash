# -*- coding: utf-8 -*-
import urllib.request, sys
sys.stdout.reconfigure(encoding="utf-8")
d = urllib.request.urlopen("http://127.0.0.1:8300/static/assets/tutorials.js?v=20260818g").read().decode("utf-8")
lines = d.split("\n")
for i in range(786, 802):
    print(i+1, ":", repr(lines[i]))
