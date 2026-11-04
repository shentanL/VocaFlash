# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/wrongs.js'
t = open(p, encoding='utf-8').read()

# A) 单题 OCR 预览表单：加「题目原文/材料」输入框
old = '''      + '<div id="mSingleForm">'
      + '<label class="f-label">题干 *</label><textarea class="input" id="mQ" rows="4">' + esc(text) + "</textarea>"
      + '<div id="mOpts"></div>'''
new = '''      + '<div id="mSingleForm">'
      + '<label class="f-label">题目原文/材料（阅读、完形等大题干，可留空）</label><textarea class="input" id="mCtx" rows="3" placeholder="粘贴阅读原文/完形短文/翻译材料等"></textarea>'
      + '<label class="f-label">题干 *</label><textarea class="input" id="mQ" rows="4">' + esc(text) + "</textarea>"
      + '<div id="mOpts"></div>'''
assert old in t
t = t.replace(old, new)

# B) applyQ 时若 parser 返回了 context，填充 mCtx
old = '''      const applyQ = (q) => {
        if (q.question) mask.querySelector("#mQ").value = q.question;
        const opts = q.options || {};'''
new = '''      const applyQ = (q) => {
        if (q.question) mask.querySelector("#mQ").value = q.question;
        const mCtx = mask.querySelector("#mCtx");
        if (mCtx && q.context) mCtx.value = q.context;
        const opts = q.options || {};'''
assert old in t
t = t.replace(old, new)

# C) 单题保存提交 context
old = '''        await apiPost("/api/wrongs", {
          question: q,
          options: Object.keys(options).length ? options : undefined,
          correct_answer: mask.querySelector("#mA").value.trim(),
          explanation: mask.querySelector("#mE").value.trim(),
          category: mask.querySelector("#mC").value.trim(),
          image_path: imagePath,
        });'''
new = '''        await apiPost("/api/wrongs", {
          question: q,
          options: Object.keys(options).length ? options : undefined,
          correct_answer: mask.querySelector("#mA").value.trim(),
          explanation: mask.querySelector("#mE").value.trim(),
          category: mask.querySelector("#mC").value.trim(),
          image_path: imagePath,
          context: mask.querySelector("#mCtx") ? mask.querySelector("#mCtx").value.trim() : "",
        });'''
assert old in t
t = t.replace(old, new)

# D) 多题批量模式：识别共享材料 + 保存 context
old = '''        const selData = pr.questions.map((q) => ({
          no: q.no,
          question: q.question || "",
          options: q.options || {},
          correct_answer: (q.match ? q.match.answer : "") || "",
          explanation: (q.match ? q.match.explanation : "") || "",
          category: (q.match ? q.match.category : "") || "",
          user_answer: (q.marked_answers && q.marked_answers[0]) || "",
        }));'''
new = '''        // 共享材料：取第一道题的 context（parser 提取的阅读/完形原文）
        const sharedCtx = (pr.questions[0] && pr.questions[0].context) || "";
        const selData = pr.questions.map((q) => ({
          no: q.no,
          question: q.question || "",
          options: q.options || {},
          correct_answer: (q.match ? q.match.answer : "") || "",
          explanation: (q.match ? q.match.explanation : "") || "",
          category: (q.match ? q.match.category : "") || "",
          user_answer: (q.marked_answers && q.marked_answers[0]) || "",
          context: q.context || "",
        }));'''
assert old in t
t = t.replace(old, new)

# E) 批量模式界面：加共享材料输入框（可编辑，作用于所有题）
old = '''          + '<button class="btn btn-ghost" id="mAllOn">全选</button>'
          + '<button class="btn btn-ghost" id="mAllOff">全不选</button></div></div>'
          + '<div id="mSelList" class="sel-list"></div>'
          + '<div class="fs12 dim mt8">已选 <b id="mSelCount">' + selSet.size + "</b> / " + pr.count + " 道 · 题型与正确答案由题库+AI 判定</div>"'''
new = '''          + '<button class="btn btn-ghost" id="mAllOn">全选</button>'
          + '<button class="btn btn-ghost" id="mAllOff">全不选</button></div></div>'
          + '<label class="f-label" style="margin-top:10px">题目原文/材料（阅读、完形等大题干，作用于本次所有题，可改）</label>'
          + '<textarea class="input" id="mSharedCtx" rows="2">' + esc(sharedCtx) + "</textarea>"
          + '<div id="mSelList" class="sel-list"></div>'
          + '<div class="fs12 dim mt8">已选 <b id="mSelCount">' + selSet.size + "</b> / " + pr.count + " 道 · 题型与正确答案由题库+AI 判定</div>"'''
assert old in t
t = t.replace(old, new)

# F) 批量保存：把共享材料 context 附带提交（每道题都用 mSharedCtx）
old = '''        batchBtn.onclick = async () => {
          const items = [];
          selData.forEach((_, k) => {
            if (!selSet.has(k)) return;
            const it = readRow(k);
            if (it.question && it.question.trim()) {
              items.push({ question: it.question, options: it.options, correct_answer: it.correct_answer,
                           explanation: it.explanation, category: it.category });
            }
          });'''
new = '''        batchBtn.onclick = async () => {
          const sharedCtxVal = mask.querySelector("#mSharedCtx") ? mask.querySelector("#mSharedCtx").value.trim() : "";
          const items = [];
          selData.forEach((_, k) => {
            if (!selSet.has(k)) return;
            const it = readRow(k);
            if (it.question && it.question.trim()) {
              items.push({ question: it.question, options: it.options, correct_answer: it.correct_answer,
                           explanation: it.explanation, category: it.category, context: sharedCtxVal });
            }
          });'''
assert old in t
t = t.replace(old, new)

# G) 手动录入：加题目原文输入框 + 提交
old = '''      + '<label class="f-label">题干 *</label><textarea class="input" id="mQ" rows="3"></textarea>'
      + '<label class="f-label">正确答案</label><input class="input" id="mA" placeholder="如：B">'
      + '<label class="f-label">解析</label><textarea class="input" id="mE" rows="2"></textarea>'
      + '<label class="f-label">题型分类</label><input class="input" id="mC" list="typeList" placeholder="如：从句·名词性">'
      + '<button class="btn btn-primary btn-block mt14" id="mSave">' + icon("check", 15) + "保存</button>"'''
new = '''      + '<label class="f-label">题目原文/材料（阅读、完形等大题干，可留空）</label><textarea class="input" id="mCtx" rows="3" placeholder="粘贴阅读原文/完形短文/翻译材料等"></textarea>'
      + '<label class="f-label">题干 *</label><textarea class="input" id="mQ" rows="3"></textarea>'
      + '<label class="f-label">正确答案</label><input class="input" id="mA" placeholder="如：B">'
      + '<label class="f-label">解析</label><textarea class="input" id="mE" rows="2"></textarea>'
      + '<label class="f-label">题型分类</label><input class="input" id="mC" list="typeList" placeholder="如：从句·名词性">'
      + '<button class="btn btn-primary btn-block mt14" id="mSave">' + icon("check", 15) + "保存</button>"'''
assert old in t
t = t.replace(old, new)

old = '''        await apiPost("/api/wrongs", {
          question: q, correct_answer: mask.querySelector("#mA").value.trim(),
          explanation: mask.querySelector("#mE").value.trim(),
          category: mask.querySelector("#mC").value.trim(),
        });'''
new = '''        await apiPost("/api/wrongs", {
          question: q, correct_answer: mask.querySelector("#mA").value.trim(),
          explanation: mask.querySelector("#mE").value.trim(),
          category: mask.querySelector("#mC").value.trim(),
          context: mask.querySelector("#mCtx") ? mask.querySelector("#mCtx").value.trim() : "",
        });'''
assert old in t
t = t.replace(old, new)

open(p, 'w', encoding='utf-8').write(t)
print('front ctx2 patched')
