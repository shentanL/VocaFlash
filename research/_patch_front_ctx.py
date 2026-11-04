# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/wrongs.js'
t = open(p, encoding='utf-8').read()

# 1) wrongCard 加「题目原文」可折叠区块
old = '''      + '<div class="wrong-q">' + esc(w.question) + "</div>"
      + opts
      + '<div class="fs13 mt8">正确答案（程序判定） <b class="ok-t mono">' + esc(w.correct_answer || "—") + "</b></div>"'''
new = '''      + (w.context ? '<div class="wrong-ctx"><button class="ctx-toggle" data-ctx="w' + w.id + '">'
          + icon("book", 13) + " 题目原文/材料 <span class=\"ctx-arrow\">▾</span></button>"
          + '<div class="ctx-body hidden" id="ctx' + w.id + '">' + esc(w.context).replace(/\\n/g, "<br>") + "</div></div>" : "")
      + '<div class="wrong-q">' + esc(w.question) + "</div>"
      + opts
      + '<div class="fs13 mt8">正确答案（程序判定） <b class="ok-t mono">' + esc(w.correct_answer || "—") + "</b></div>"'''
assert old in t
t = t.replace(old, new)

# 2) bindCard 绑定 ctx-toggle 折叠
old = '''    el.querySelectorAll("[data-act]").forEach((b) => {
      b.onclick = () => {
        const act = b.dataset.act;
        if (act === "del") delWrong(w, el);
        else if (act === "ai") aiExplain(w, el);
        else if (act === "retrain") retrain(w, el);
      };
    });'''
new = '''    el.querySelectorAll("[data-act]").forEach((b) => {
      b.onclick = () => {
        const act = b.dataset.act;
        if (act === "del") delWrong(w, el);
        else if (act === "ai") aiExplain(w, el);
        else if (act === "retrain") retrain(w, el);
      };
    });
    const ctxBtn = el.querySelector(".ctx-toggle");
    if (ctxBtn) ctxBtn.onclick = () => {
      const body = el.querySelector(".ctx-body");
      if (body) {
        body.classList.toggle("hidden");
        ctxBtn.querySelector(".ctx-arrow").textContent = body.classList.contains("hidden") ? "▸" : "▾";
        sfx.play("tap");
      }
    };'''
assert old in t
t = t.replace(old, new)

open(p, 'w', encoding='utf-8').write(t)
print('front ctx card patched')
