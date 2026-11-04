# -*- coding: utf-8 -*-
import json, io, sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"app")
from vocab_features import tier_of

for name, path in [("中考","vocab_zhongkao.json"),("专升本","vocab_zhuanshengben.json"),("四级","vocab_cet4.json")]:
    d = json.load(io.open(r"app\data\%s" % path, encoding="utf-8"))
    items = d if isinstance(d, list) else d.get("words", [])
    tiers = Counter(tier_of((w.get("word") or "") if isinstance(w, dict) else str(w)) for w in items)
    print(name, "total", len(items), "tiers", dict(tiers))
