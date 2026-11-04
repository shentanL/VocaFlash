# -*- coding: utf-8 -*-
import sys
path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = """  function load() {
    try {
    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      try {
        if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
        window.__starRoots = d.roots || {};
        buildData(d);
        layoutOverview();
        bind();
        updateChrome();
        requestAnimationFrame(frame);
      } catch (err) {
      }
    }).catch(function (e) { meta("星链加载失败：" + (e.message || e)); });
    } catch (e) { }
  }"""
new = """  function load() {
    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }
      window.__starRoots = d.roots || {};
      buildData(d);
      layoutOverview();
      bind();
      updateChrome();
      meta("总览 · " + families.length + " 个词根家族 · " + indies.length + " 个独立词 · 点家族星展开，悬停看义");
      requestAnimationFrame(frame);
    }).catch(function (e) { meta("星链加载失败：" + (e.message || e)); });
  }"""
if old not in text:
    print("[MISS]")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] load() cleaned")
