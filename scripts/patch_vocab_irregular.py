# -*- coding: utf-8 -*-
"""给 /vocab 必背变形页加真题命中证据展示 v3"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
p = r"backend/frontend/assets/vocab.js"
src = io.open(p, encoding="utf-8").read()

old1 = 'let gh = "";'
new1 = '''let gh = '<div style="font-size:13px;color:var(--dim,#7a8699);background:rgba(79,140,255,.08);border:1px dashed rgba(79,140,255,.35);border-radius:12px;padding:10px 14px;margin:6px 0 14px;line-height:1.7">✅ 本表全部经过浙江专升本真题实测：卡片上的 “真题 × N” = 该词形在浙江历年真题中出现的总次数，数字越大越优先背。选词填空(15选10)考的就是这些变形。</div>';'''

old2 = 'esc(w.en) + "</div>"'
new2 = '''esc(w.en)
        + (w.freq ? '<span style="margin-left:8px;font-size:11px;font-weight:700;color:#4f8cff;background:rgba(79,140,255,.12);padding:2px 9px;border-radius:999px;vertical-align:middle;white-space:nowrap" title="该词形在浙江专升本真题中出现的总次数">真题×' + w.freq + '</span>' : '')
        + "</div>"'''

cnt1 = src.count(old1)
cnt2 = src.count(old2)
print("old1 出现次数:", cnt1, " old2 出现次数:", cnt2)
assert cnt1 == 1, "banner anchor not unique: " + str(cnt1)
assert cnt2 == 1, "card anchor not unique: " + str(cnt2)
src = src.replace(old1, new1).replace(old2, new2)
io.open(p, "w", encoding="utf-8", newline="").write(src)
print("patch ok")
