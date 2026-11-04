# -*- coding: utf-8 -*-
import sys
path = "backend/frontend/assets/star.js"
raw = open(path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
old = """  resize();
  load();
})();"""
new = """  window.__starDbg = function () {
    return { view: view, fam: families.length, ind: indies.length, scale: scale, panX: panX, panY: panY,
             curWord: wordCenter ? wordCenter.w : "", famRoot: famRoot ? famRoot.root : "" };
  };

  resize();
  load();
})();"""
if old not in text:
    print("[MISS]")
    sys.exit(1)
text = text.replace(old, new, 1)
open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
print("[OK] debug hook added")
