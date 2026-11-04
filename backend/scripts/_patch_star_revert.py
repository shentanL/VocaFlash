# -*- coding: utf-8 -*-
"""撤销词库详情弹窗里的星链（独立页专属）。"""
import sys, os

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
    ("""<script src="/static/assets/stargraph.js?v=20260819e"></script>
<script src="/static/assets/vocab.js?v=20260819e"></script>""",
     """<script src="/static/assets/vocab.js?v=20260819e"></script>"""),
])
ok2 = patch("backend/frontend/assets/vocab.js", [
    ("""      + '<div id="mGraph"></div>'
      + '<div id="mDetail"></div>'""",
     """      + '<div id="mDetail"></div>'"""),
    ("""    }).catch(() => {});
    apiGet("/api/vocab/graph?word=" + encodeURIComponent(w.word || w.phrase || "")).then((gd) => {
      const zg = mask.querySelector("#mGraph");
      if (zg && gd && gd.center && typeof window.renderStarGraph === "function") {
        window.renderStarGraph(zg, gd);
      }
    }).catch(() => {});""",
     """    }).catch(() => {});"""),
])

# 删除旧 stargraph.js
if os.path.exists("backend/frontend/assets/stargraph.js"):
    os.remove("backend/frontend/assets/stargraph.js")
    print("[OK] stargraph.js 已删除")

# 删除 app.css 里 .sg-* 星链图旧样式（只留 .star-* 独立页样式）
css_path = "backend/frontend/assets/app.css"
raw = open(css_path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
text = raw.decode("utf-8-sig")
start_marker = "/* ---------- 单词关系星链图（词源星图） ---------- */"
end_marker = "/* ---------- 首页星链入口横幅 ---------- */"
if start_marker in text and end_marker in text:
    s = text.index(start_marker)
    e = text.index(end_marker)
    text = text[:s] + text[e:]
    open(css_path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] .sg-* 旧样式已移除")
else:
    print("[SKIP] 样式标记未找到，跳过")

sys.exit(0 if (ok1 and ok2) else 1)
