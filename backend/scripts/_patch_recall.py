# -*- coding: utf-8 -*-
"""补丁：①生词本拼写也屏蔽基础词 ②复习卡主动回忆(正面藏词) ③复习卡不自动发音。"""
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
    print("[SAVED] %s" % path)
    return True

# ① db.py：拼写训练生词本也过滤基础词
ok1 = patch("backend/app/db.py", [
    ('''            " JOIN words w ON w.id=r.word_id WHERE r.collected=1")''',
     '''            " JOIN words w ON w.id=r.word_id WHERE r.collected=1"
            + self._blocked_cond("w")'''),
])

# ②③ study.js
ok2 = patch("backend/frontend/assets/study.js", [
    ("""    $("fcFront").innerHTML =
      (c.is_new ? '<span class="pill green" style="margin-bottom:12px">新词</span>' : '<span class="pill blue" style="margin-bottom:12px">复习</span>')
      + '<div class="fc-word">' + esc(c.word) + "</div>"
      + '<div class="fc-phonetic">/' + esc(c.phonetic || "") + '/</div>'
      + '<div class="fc-ex" id="fcEx"></div>'
      + '<div class="btn-row" style="justify-content:center;margin-top:20px">'
      + '<button class="btn btn-ghost listen-btn" onclick="event.stopPropagation()">' + icon("volume", 15) + "听发音</button>"
      + "</div>"
      + '<div class="fc-hint">' + icon("eye", 14) + "点击卡片查看释义</div>";""",
     """    $("fcFront").innerHTML =
      (c.is_new
        ? '<span class="pill green" style="margin-bottom:12px">新词 · 先学再看</span>'
          + '<div class="fc-word">' + esc(c.word) + "</div>"
          + '<div class="fc-phonetic">/' + esc(c.phonetic || "") + '/</div>'
          + '<div class="fc-ex" id="fcEx"></div>'
        : '<span class="pill blue" style="margin-bottom:12px">复习 · 先回忆再核对</span>'
          + '<div class="fc-recall">' + icon("eye", 22) + '<div class="fc-phonetic big">/' + esc(c.phonetic || "…") + '/</div>'
          + '<div class="fc-recall-tip">点击翻面 · 说出这个单词</div></div>'
          + '<div class="fc-ex" id="fcEx" style="display:none"></div>')
      + '<div class="btn-row" style="justify-content:center;margin-top:20px">'
      + '<button class="btn btn-ghost listen-btn" onclick="event.stopPropagation()">' + icon("volume", 15) + (c.is_new ? "听发音" : "听发音猜词") + "</button>"
      + "</div>"
      + '<div class="fc-hint">' + icon("eye", 14) + (c.is_new ? "点击卡片查看释义" : "翻面核对，别偷看") + "</div>";"""),
    ("""    $("fcBack").innerHTML =
      '<div class="fc-meaning">' + esc(c.meaning || "（暂无释义）") + "</div>"
      + (c.example ?""",
     """    $("fcBack").innerHTML =
      '<div class="fc-word fc-back-word">' + esc(c.word) + "</div>"
      + '<div class="fc-meaning">' + esc(c.meaning || "（暂无释义）") + "</div>"
      + (c.example ?"""),
    ("""  function autoSpeakNewCard(c) {
    if (!c || !c.word) return;
    const token = ++autoSpeakSeq;
    const exs = frontExs();
    const exText = exs && exs[0] ? exs[0].en : (c.example || "");
    speak(c.word, {
      onEnd: () => { if (token === autoSpeakSeq && exText) speak(exText); },
    });
  }""",
     """  function autoSpeakNewCard(c) {
    if (!c || !c.word) return;
    if (!c.is_new) return;   // 复习卡：主动回忆，不自动发音（避免泄露单词）
    const token = ++autoSpeakSeq;
    const exs = frontExs();
    const exText = exs && exs[0] ? exs[0].en : (c.example || "");
    speak(c.word, {
      onEnd: () => { if (token === autoSpeakSeq && exText) speak(exText); },
    });
  }"""),
])

sys.exit(0 if (ok1 and ok2) else 1)
