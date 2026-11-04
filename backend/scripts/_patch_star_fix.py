# -*- coding: utf-8 -*-
"""修补 star.js 若干逻辑问题。"""
import sys

path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")

pairs = [
    # 1) 存词根含义表
    ("""    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
      buildLayout(d);""",
     """    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
      window.__starRoots = d.roots || {};
      buildLayout(d);"""),
    # 2) 词根连线用 nodePos 计算坐标
    ("""      ctx.beginPath();
      for (i = 0; i < ids.length; i++) {
        var nd = nodes[ids[i]];
        var p = toScreen(nd.x || 0, nd.y || 0, cx, cy);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();""",
     """      ctx.beginPath();
      for (i = 0; i < ids.length; i++) {
        var p = nodePos(nodes[ids[i]], cx, cy);
        if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();"""),
    # 3) 声明拖拽变量
    ("""  var dragging = false, moved = false, downX = 0, downY = 0;""",
     """  var dragging = false, moved = false, downX = 0, downY = 0, downSX = 0, downSY = 0;"""),
    # 4) focusOn 清理冗余
    ("""  function focusOn(i) {
    focus = i;
    var nd = nodes[i];
    scale = Math.max(scale, 2.2);
    panX = nd.x * unit - 0; panY = nd.y * unit - 0;
    // 让节点居中：pan = world*unit - 0 即偏移 0，需要再减 (目标屏幕中心-画布中心)/scale
    panX = nd.x * unit; panY = nd.y * unit;
    showInfo(i, true);""",
     """  function focusOn(i) {
    focus = i;
    var nd = nodes[i];
    scale = Math.max(scale, 2.2);
    // 让节点居中：screenX = W/2 + (x*unit - panX)*scale，令 screenX = W/2 → panX = x*unit
    panX = nd.x * unit; panY = nd.y * unit;
    showInfo(i, true);"""),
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
