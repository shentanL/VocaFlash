# -*- coding: utf-8 -*-
import json, urllib.request
req = urllib.request.Request("http://127.0.0.1:8300/api/wt/exams")
with urllib.request.urlopen(req, timeout=60) as resp:
    d = json.loads(resp.read().decode("utf-8"))
print("total", d["total"])
tl = d["translation"]
print("translation sample:")
for t in tl[:5]:
    print("  ", t["kind"], "| no", t["no"], "| source", t["source"], "| prompt", (t["prompt"] or "")[:40], "| ans", (t["answer"] or "")[:40])
# anomalies
print("trans nulls:", sum(1 for t in tl if not t.get("prompt")), "empty answer:", sum(1 for t in tl if not t.get("answer")), "no is None:", sum(1 for t in tl if t.get("no") is None))
wr = d["writing"]
print("writing sample:")
for w in wr[:3]:
    print("  no", w["no"], "|", (w["prompt"] or "")[:50], "| outline", (w["outline"] or "")[:60], "| ans", (w["answer"] or "")[:40])
print("writing nulls:", sum(1 for w in wr if not w.get("prompt")), "empty ans:", sum(1 for w in wr if not w.get("answer")), "no None:", sum(1 for w in wr if w.get("no") is None))
