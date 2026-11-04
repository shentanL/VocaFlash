# -*- coding: utf-8 -*-
"""补丁：注册 /star 路由 + 导航加星链 + 首页入口 + 样式。"""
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

# 1) main.py 注册 /star
ok1 = patch("backend/app/main.py", [
    ("""        for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "essay"):""",
     """        for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "essay", "star"):"""),
])

# 2) 导航加星链
ok2 = patch("backend/frontend/assets/app.js", [
    ("""  { key: "study", href: "/study", label: "背单词", ic: "layers" },""",
     """  { key: "study", href: "/study", label: "背单词", ic: "layers" },
  { key: "star", href: "/star", label: "星链", ic: "sparkles" },"""),
])

# 3) 首页入口横幅
ok3 = patch("backend/frontend/assets/index.js", [
    ("""      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

      + '</div>';""",
     """      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

      + '<a class="card star-entry" href="/star">'
      + '<span class="se-ic">' + icon("sparkles", 22) + '</span>'
      + '<span class="grow"><span class="se-t">词库星链 ✦ 看整个专升本的词</span>'
      + '<span class="se-s">4137 个词组成一片星空：按难度分层、同根相连，悬停查词、点击发音</span></span>'
      + '<span class="se-arrow">' + icon("chevR", 18) + '</span></a>'

      + '</div>';"""),
])

# 4) 入口样式
ok4 = patch("backend/frontend/assets/app.css", [
    ("""/* ---------- 词库星链（全屏星系） ---------- */""",
     """/* ---------- 首页星链入口横幅 ---------- */
.star-entry { display: flex; align-items: center; gap: 14px; margin-top: 14px; padding: 16px 18px;
  background: linear-gradient(120deg, rgba(23,37,60,.85), rgba(30,20,50,.85));
  border: 1px solid rgba(255,212,121,.28); border-radius: 18px; text-decoration: none; color: inherit;
  position: relative; overflow: hidden; transition: transform .2s var(--ease), border-color .2s var(--ease), box-shadow .2s var(--ease); }
.star-entry:hover { transform: translateY(-2px); border-color: rgba(255,212,121,.55);
  box-shadow: 0 10px 34px rgba(232,168,56,.18); }
.star-entry::after { content: ""; position: absolute; width: 220px; height: 220px; right: -60px; top: -80px;
  background: radial-gradient(circle, rgba(199,146,234,.22), transparent 70%); pointer-events: none; }
.star-entry .se-ic { color: #ffd479; filter: drop-shadow(0 0 10px rgba(255,212,121,.6)); }
.star-entry .se-t { display: block; font-weight: 800; font-size: 16px; color: #ffd479; }
.star-entry .se-s { display: block; font-size: 12.5px; color: #9fb6cf; margin-top: 3px; }
.star-entry .se-arrow { color: #7fb2d9; }

/* ---------- 词库星链（全屏星系） ---------- */"""),
])

sys.exit(0 if (ok1 and ok2 and ok3 and ok4) else 1)
