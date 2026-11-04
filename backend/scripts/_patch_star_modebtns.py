# -*- coding: utf-8 -*-
"""补丁：star.html 加模式按钮容器 + CSS。"""
import sys

# --- star.html ---
p1 = "backend/frontend/star.html"
raw = open(p1, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = """    <div class="star-controls">
      <div class="chips" id="starTiers">"""
new = """    <div class="star-controls">
      <div id="starModeBtns" class="star-mode-btns"></div>
      <div class="chips" id="starTiers">"""
if old not in text:
    print("[MISS] star.html anchor")
    sys.exit(1)
text = text.replace(old, new, 1)
open(p1, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] star.html mode btns")

# --- CSS ---
p2 = "backend/frontend/assets/app.css"
raw2 = open(p2, "rb").read()
bom2 = raw2.startswith(b"\xef\xbb\xbf")
text2 = raw2.decode("utf-8-sig")
anchor = ".star-controls .chip { background: rgba(9,14,22,.72); backdrop-filter: blur(4px); }"
addition = anchor + "\n.star-mode-btns { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }"
if anchor not in text2:
    print("[MISS] css anchor")
    sys.exit(1)
text2 = text2.replace(anchor, addition, 1)
open(p2, "wb").write(text2.encode("utf-8-sig" if bom2 else "utf-8"))
print("[OK] css mode btns")
