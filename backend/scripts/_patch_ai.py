# -*- coding: utf-8 -*-
"""coachFollow/coachProduce 答错反馈加 AI 讲解按钮"""
import io
P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()

# ---- coachFollow：在 fbHtml 组装后、nxt 创建前插入 AI 按钮 ----
old = '''        fbHtml += (c.why ? '<div class="fb-row">' + esc(c.why) + "</div>" : "");
        $("coachFb").appendChild(coachFb(ok, fbHtml));
        const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");'''
new = '''        fbHtml += (c.why ? '<div class="fb-row">' + esc(c.why) + "</div>" : "");
        $("coachFb").appendChild(coachFb(ok, fbHtml));
        if (!ok) coachAiBtn(c.q, opts, picked, c.answer);
        const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");'''
assert old in src
src = src.replace(old, new, 1)

# ---- coachProduce：在 fb 加入后加 AI 按钮 ----
old2 = '''      $("coachFb").appendChild(fb);
      const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");'''
new2 = '''      $("coachFb").appendChild(fb);
      if (!ok) coachAiBtn(c.cn, null, v || "(未填写)", c.answer);
      const nxt = coachBig(ok ? "下一口" : (s.retry ? "再试一次" : "下一口"), ok ? "arrowR" : "refresh");'''
assert old2 in src
src = src.replace(old2, new2, 1)

# ---- 新增 coachAiBtn 函数（插在 misTrack 之后） ----
old3 = '''  function misTopList(n) { return misTop(n); }'''
new3 = '''  function coachAiBtn(q, opts, your, correct) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn-ghost coach-ai";
    b.innerHTML = icon("sparkles", 14) + "AI 讲这道题";
    b.onclick = async () => {
      b.disabled = true;
      b.innerHTML = icon("sparkles", 14) + "AI 讲解中…";
      try {
        const r = await apiPost("/api/ai/explain/wrong", {
          question: q, options: opts || null, your_answer: your, correct_answer: correct
        });
        const text = r.explain || r.text || r.answer || "";
        const div = document.createElement("div");
        div.className = "fb-panel mt8 coach-ai-out";
        div.innerHTML = '<div class="flex" style="font-weight:800;color:var(--primary);gap:6px">' + icon("sparkles", 14) + "AI 讲解</div>"
          + '<div class="mt6" style="white-space:pre-wrap">' + esc(text) + "</div>";
        $("coachFb").appendChild(div);
      } catch (e) {
        const div = document.createElement("div");
        div.className = "fb-panel bad mt8";
        div.innerHTML = esc(e.message || "AI 暂时不可用，先用上面的规则错因");
        $("coachFb").appendChild(div);
      }
    };
    $("coachFb").appendChild(b);
  }
  function misTopList(n) { return misTop(n); }'''
assert old3 in src
src = src.replace(old3, new3, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("ai button patched")
