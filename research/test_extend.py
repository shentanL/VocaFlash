# -*- coding: utf-8 -*-
import json, time, urllib.request

def post(path, data=None, headers=None):
    req = urllib.request.Request("http://127.0.0.1:8300" + path, data=data, headers=headers or {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=200) as resp:
        return json.loads(resp.read().decode("utf-8"))

t0 = time.time()
r = post("/api/phonetics/scenarios/intro/extend", data=b"{}")
print("extend", round(time.time()-t0,1), "s source", r["source"], "n", len(r["lines"]))
for l in r["lines"]:
    print(" ", l["who"], "|", l["en"], "|", l["cn"])
