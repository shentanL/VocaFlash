# -*- coding: utf-8 -*-
import sys
path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = """    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      try { document.title = "STARJS-LOADED"; } catch (e) {}
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
      window.__starRoots = d.roots || {};
      buildData(d);
      layoutOverview();
      bind();
      updateChrome();
      requestAnimationFrame(frame);
    })"""
new = """    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      try {
        try { document.title = "STARJS-LOADED"; } catch (e) {}
        if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
        window.__starRoots = d.roots || {};
        buildData(d);
        try { document.title = "S2-layout"; } catch (e) {}
        layoutOverview();
        try { document.title = "S3-bind"; } catch (e) {}
        bind();
        try { document.title = "S4-chrome"; } catch (e) {}
        updateChrome();
        try { document.title = "S5-frame"; } catch (e) {}
        requestAnimationFrame(frame);
        try { document.title = "STARJS-ALL-OK"; } catch (e) {}
      } catch (err) {
        try { document.title = "STARJS-THROW:" + err.message; } catch (e) {}
      }
    })"""
if old not in text:
    print("[MISS]")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] step diagnostics")
