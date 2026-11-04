# -*- coding: utf-8 -*-
"""补丁：vocab.html 引入 stargraph.js；vocab.js 弹窗挂载星链图。"""
import sys

def patch(path, pairs, must_all=True):
    raw = open(path, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    ok = []
    for old, new in pairs:
        if old not in text:
            print("[MISS] %s: %r" % (path, old[:60]))
            ok.append(False)
            continue
        text = text.replace(old, new, 1)
        ok.append(True)
        print("[OK] %s" % path)
    if must_all and not all(ok):
        print("[ABORT] %s" % path)
        return False
    open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
    print("[SAVED] %s (bom=%s)" % (path, bom))
    return True

ok1 = patch("backend/frontend/vocab.html", [
    ("""<script src="/static/assets/vocab.js?v=20260819e"></script>""",
     """<script src="/static/assets/stargraph.js?v=20260819e"></script>
<script src="/static/assets/vocab.js?v=20260819e"></script>"""),
])

ok2 = patch("backend/frontend/assets/vocab.js", [
    # 弹窗里加星链图容器（释义面板之后、详情之前）
    ("""      + '<div id="mDetail"></div>'""",
     """      + '<div id="mGraph"></div>'
      + '<div id="mDetail"></div>'"""),
    # 详情加载后并行拉星链接口并渲染
    ("""      z.querySelectorAll(".vx-listen").forEach((b) => { b.onclick = () => { speak(b.dataset.t); sfx.play("tap"); }; });
    }).catch(() => {});""",
     """      z.querySelectorAll(".vx-listen").forEach((b) => { b.onclick = () => { speak(b.dataset.t); sfx.play("tap"); }; });
    }).catch(() => {});
    apiGet("/api/vocab/graph?word=" + encodeURIComponent(w.word || w.phrase || "")).then((gd) => {
      const zg = mask.querySelector("#mGraph");
      if (zg && gd && gd.center && typeof window.renderStarGraph === "function") {
        window.renderStarGraph(zg, gd);
      }
    }).catch(() => {});"""),
])

sys.exit(0 if (ok1 and ok2) else 1)
