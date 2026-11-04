# -*- coding: utf-8 -*-
import urllib.request, json, sys
sys.stdout.reconfigure(encoding="utf-8")
d = json.load(urllib.request.urlopen("http://127.0.0.1:8300/api/grammar/tutorials/1/lesson"))
fol = [c for c in d["cards"] if c["type"] == "follow"]
print("follows:", len(fol), "| meta on first:", json.dumps(fol[0].get("meta"), ensure_ascii=False)[:160])
