# -*- coding: utf-8 -*-
import sys
path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
# 1) IIFE 尾部（load 前）标记
old1 = """  window.__starDbg = function () {
    return { view: view, fam: families.length, ind: indies.length, scale: scale, panX: panX, panY: panY,
             curWord: wordCenter ? wordCenter.w : "", famRoot: famRoot ? famRoot.root : "" };
  };

  resize();
  load();
})();"""
new1 = """  window.__starDbg = function () {
    return { view: view, fam: families.length, ind: indies.length, scale: scale, panX: panX, panY: panY,
             curWord: wordCenter ? wordCenter.w : "", famRoot: famRoot ? famRoot.root : "" };
  };

  try { document.title = "STARJS-OK"; } catch (e) {}
  resize();
  load();
})();"""
# 2) load 内 try/catch 写错误
old2 = """  function load() {
    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }"""
new2 = """  function load() {
    try {
    apiGet("/api/vocab/star?deck_key=zhuanshengben").then(function (d) {
      try { document.title = "STARJS-LOADED"; } catch (e) {}
      if (!d || !d.words || !d.words.length) { meta("星链加载失败：词库为空"); return; }"""
ok = True
if old1 not in text:
    print("[MISS] anchor1"); ok = False
else:
    text = text.replace(old1, new1, 1)
if old2 not in text:
    print("[MISS] anchor2"); ok = False
else:
    text = text.replace(old2, new2, 1)
# 给 load 的 catch 也写标题
old3 = """    }).catch(function (e) { meta("星链加载失败：" + (e.message || e)); });
  }"""
new3 = """    }).catch(function (e) { try { document.title = "STARJS-API-ERR:" + (e.message || e); } catch (x) {} meta("星链加载失败：" + (e.message || e)); });
    } catch (e) { try { document.title = "STARJS-LOAD-THROW:" + e.message; } catch (x) {} }
  }"""
if old3 not in text:
    print("[MISS] anchor3"); ok = False
else:
    text = text.replace(old3, new3, 1)
if not ok:
    sys.exit(1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] diagnostics added")
