# -*- coding: utf-8 -*-
"""修复 vocab.js: 必背变形标签页无法通过 ?tab=irregular 直达 + localStorage 覆盖 URL 参数"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
p = r"backend/frontend/assets/vocab.js"
src = io.open(p, encoding="utf-8").read()

old = """  tab = store.get("vocabTab", tab);
  if (!["words", "polysemy", "phrases"].includes(tab)) tab = "words";"""
new = """  {
    const urlTab = qs.get("tab");
    tab = urlTab ? urlTab : store.get("vocabTab", tab);
    if (!["words", "polysemy", "phrases", "irregular"].includes(tab)) tab = "words";
  }"""

cnt = src.count(old)
print("anchor 出现次数:", cnt)
assert cnt == 1, "anchor not unique: " + str(cnt)
src = src.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(src)
print("fix ok")
