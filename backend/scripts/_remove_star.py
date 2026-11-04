# -*- coding: utf-8 -*-
"""彻底移除星链功能：导航/首页/路由/接口/页面文件/样式。"""
import sys, os

def patch(path, pairs, must_all=True):
    raw = open(path, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    ok = []
    for old, new in pairs:
        if old not in text:
            print("[MISS] %s: %r" % (path, old[:50]))
            ok.append(False)
            continue
        text = text.replace(old, new, 1)
        ok.append(True)
        print("[OK] %s" % path)
    if must_all and not all(ok):
        print("[ABORT] %s" % path)
        return False
    open(path, "wb").write(text.encode("utf-8-sig" if bom else "utf-8"))
    print("[SAVED] %s" % path)
    return True

# 1) main.py 路由移除 star
ok1 = patch("backend/app/main.py", [
    ('''for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "essay", "star"):''',
     '''for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "essay"):'''),
])

# 2) app.js 导航移除星链
ok2 = patch("backend/frontend/assets/app.js", [
    ('''  { key: "star", href: "/star", label: "星链", ic: "sparkles" },
''', ''),
])

# 3) index.js 移除首页星链横幅
ok3 = patch("backend/frontend/assets/index.js", [
    ('''      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

      + '<a class="card star-entry" href="/star">'
      + '<span class="se-ic">' + icon("sparkles", 22) + '</span>'
      + '<span class="grow"><span class="se-t">词库星链 ✦ 看整个专升本的词</span>'
      + '<span class="se-s">4137 个词组成一片星空：按难度分层、同根相连，悬停查词、点击发音</span></span>'
      + '<span class="se-arrow">' + icon("chevR", 18) + '</span></a>'

      + '</div>';''',
     '''      + renderWordCard(hasWords, revN, newWordN, wordMin, dk, chips, diagDone)

      + '</div>';'''),
])

# 4) app.css 删除星链全部样式（首页横幅注释 → 文件末尾）
ok4 = True
css_path = "backend/frontend/assets/app.css"
raw = open(css_path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
css = raw.decode("utf-8-sig")
marker = "/* ---------- 首页星链入口横幅 ---------- */"
if marker in css:
    css = css[:css.index(marker)].rstrip() + "\n"
    open(css_path, "wb").write(css.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] app.css 星链样式已删除")
else:
    print("[WARN] app.css 未找到星链样式标记")
    ok4 = False

# 5) decks.py 删除 /vocab/star + /vocab/graph 两个接口（保留 detail 的 meaning/phonetic 增强）
ok5 = True
deck_path = "backend/app/routers/decks.py"
raw = open(deck_path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
dt = raw.decode("utf-8-sig")
start = dt.find('@router.get("/vocab/star")')
end = dt.find('@router.get("/vocab/detail")')
if start >= 0 and end > start:
    dt = dt[:start] + dt[end:]
    open(deck_path, "wb").write(dt.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] decks.py 星链接口已删除")
else:
    print("[WARN] decks.py 未找到星链接口")
    ok5 = False

# 6) word_affix.py 删除 sibling_words
ok6 = True
wa_path = "backend/app/core/word_affix.py"
raw = open(wa_path, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
wt = raw.decode("utf-8-sig")
s = wt.find("def sibling_words")
if s >= 0:
    # 找到函数起始前的一个空行
    pre = wt.rfind("\n\n", 0, s)
    if pre >= 0:
        wt = wt[:pre] + wt[s:].rstrip() + "\n"
    else:
        wt = wt[:s] + wt[s:].rstrip() + "\n"
    open(wa_path, "wb").write(wt.encode("utf-8-sig" if bom else "utf-8"))
    print("[OK] word_affix sibling_words 已删除")
else:
    print("[WARN] word_affix 未找到 sibling_words")
    ok6 = False

# 7) 删除页面文件
for f in ("backend/frontend/star.html", "backend/frontend/assets/star.js"):
    if os.path.exists(f):
        os.remove(f)
        print("[OK] 已删除 " + f)

print("ALL DONE" if (ok1 and ok2 and ok3 and ok4 and ok5 and ok6) else "PARTIAL")
sys.exit(0 if (ok1 and ok2 and ok3 and ok4 and ok5 and ok6) else 1)
