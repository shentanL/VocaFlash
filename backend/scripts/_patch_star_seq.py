# -*- coding: utf-8 -*-
"""修复：enterWord 异步回调用请求序号防串号。"""
import sys

path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

pairs = [
    ("""  var infoCache = {};
  var dragging = false, moved = false, downX = 0, downY = 0, downSX = 0, downSY = 0;""",
     """  var infoCache = {};
  var reqSeq = 0;
  var dragging = false, moved = false, downX = 0, downY = 0, downSX = 0, downSY = 0;"""),
    ("""  function enterWord(w) {
    if (!w) return;
    if (!startWord) startWord = w;
    var g = graphCache[w];
    if (g) { setGraph(w, g); return; }
    meta("正在展开 " + w + " 的关系星图…");
    apiGet("/api/vocab/graph?word=" + encodeURIComponent(w)).then(function (d) {
      if (!d) return;
      graphCache[w] = d;
      if (curWord === w || mode === "galaxy") setGraph(w, d);
    }).catch(function () { meta("关系星图加载失败，换个词试试"); });
  }""",
     """  function enterWord(w) {
    if (!w) return;
    if (!startWord) startWord = w;
    var g = graphCache[w];
    if (g) { setGraph(w, g); return; }
    var seq = ++reqSeq;
    meta("正在展开 " + w + " 的关系星图…");
    apiGet("/api/vocab/graph?word=" + encodeURIComponent(w)).then(function (d) {
      if (!d || seq !== reqSeq) return;
      graphCache[w] = d;
      setGraph(w, d);
    }).catch(function () { if (seq === reqSeq) meta("关系星图加载失败，换个词试试"); });
  }"""),
]
ok = True
for old, new in pairs:
    if old not in text:
        print("[MISS] %r" % old[:60])
        ok = False
        continue
    text = text.replace(old, new, 1)
    print("[OK] patched")
if not ok:
    sys.exit(1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[SAVED] star.js")
