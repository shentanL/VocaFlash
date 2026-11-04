# -*- coding: utf-8 -*-
"""补丁：背单词每张新卡自动播放 单词原声 → 例句原声。"""
import sys

def patch(path, pairs, must_all=True):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    ok = []
    for old, new in pairs:
        if old not in text:
            print("[MISS] %s: %r" % (path, old[:70]))
            ok.append(False)
            continue
        cnt = text.count(old)
        text = text.replace(old, new)
        ok.append(True)
        print("[OK] %s: replaced x%d" % (path, cnt))
    if must_all and not all(ok):
        print("[ABORT] %s not fully patched" % path)
        return False
    open(path, 'wb').write(text.encode('utf-8-sig' if bom else 'utf-8'))
    print("[SAVED] %s (bom=%s)" % (path, bom))
    return True

ok1 = patch('backend/frontend/assets/app.js', [
    # speak() 支持播完回调
    ("""  __audio = new Audio(url);
  wireAudio(__audio);
  resumeAudio();
  const tryPlay = (attempt) => {""",
     """  __audio = new Audio(url);
  wireAudio(__audio);
  resumeAudio();
  if (typeof opts.onEnd === "function") {
    __audio.onended = () => { try { opts.onEnd(); } catch (e) {} };
  }
  const tryPlay = (attempt) => {"""),
])

ok2 = patch('backend/frontend/assets/study.js', [
    # 声明自动发音序号（防快速翻卡时旧音频的例句续播串到新卡）
    ("""  let spellModeChoice = store.get("spell_mode", "hint") === "blind" ? "blind" : "hint";  // 全盲/半盲：开始前选好，本轮锁定""",
     """  let spellModeChoice = store.get("spell_mode", "hint") === "blind" ? "blind" : "hint";  // 全盲/半盲：开始前选好，本轮锁定
  let autoSpeakSeq = 0;               // 自动发音序号：防止旧音频的例句续播串到新卡"""),
    # showCard 末尾自动连播：单词原声 → 例句原声
    ("""    cardShownAt = performance.now();
    const stage = document.querySelector(".fc-stage");
    stage.classList.remove("card-enter"); void stage.offsetWidth; stage.classList.add("card-enter");
  }""",
     """    cardShownAt = performance.now();
    const stage = document.querySelector(".fc-stage");
    stage.classList.remove("card-enter"); void stage.offsetWidth; stage.classList.add("card-enter");
    autoSpeakNewCard(c);
  }
  /* 每张新卡自动播放：单词原声 →（播完）→ 当前例句原声 */
  function autoSpeakNewCard(c) {
    if (!c || !c.word) return;
    const token = ++autoSpeakSeq;
    const exs = frontExs();
    const exText = exs && exs[0] ? exs[0].en : (c.example || "");
    speak(c.word, {
      onEnd: () => { if (token === autoSpeakSeq && exText) speak(exText); },
    });
  }"""),
])

sys.exit(0 if (ok1 and ok2) else 1)
