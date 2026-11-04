# -*- coding: utf-8 -*-
import urllib.request, json, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from vocab_features import tier_of

def start(lv):
    body = json.dumps({"deck_key":"zhuanshengben","session_type":"spelling","campaign_level":lv}).encode()
    req = urllib.request.Request("http://127.0.0.1:8300/api/sessions/start", data=body, headers={"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req))

for lv in [1, 3, 6, 12]:
    d = start(lv)
    words = [c.get("word_secret") or c["word"] for c in d["cards"]]
    tiers = {tier_of(w) for w in words}
    print(f"L{lv}: {len(words)}词 all_core={tiers=={'core'}} 例: {words[:3]}")

body = json.dumps({"deck_key":"zhuanshengben","session_type":"spelling","endless_wave":0}).encode()
req = urllib.request.Request("http://127.0.0.1:8300/api/sessions/start", data=body, headers={"Content-Type":"application/json"})
d = json.load(urllib.request.urlopen(req))
words = [c.get("word_secret") or c["word"] for c in d["cards"]]
print("endless w0:", len(words), "all_core:", {tier_of(w) for w in words}=={"core"}, "例:", words[:3])
