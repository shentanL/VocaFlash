# -*- coding: utf-8 -*-
import io

P = r"scripts\_gen_coach_js.py"
src = io.open(P, encoding="utf-8").read()

# 1) 在 coachKeyWords 前插入 coachHl 本地高亮函数
anchor = "  function coachKeyWords(ans) {"
hl_fn = '''  function coachHl(en, hl) {
    let out = esc(en);
    (hl || []).forEach((h) => {
      if (!h) return;
      const plain = esc(h);
      out = out.split(plain).join("<mark>" + plain + "</mark>");
    });
    return out;
  }
  function coachKeyWords(ans) {'''
assert anchor in src, "anchor missing"
src = src.replace(anchor, hl_fn, 1)

# 2) coachExample 里 hlEn -> coachHl
old_call = "hlEn(c.en, c.hl)"
assert src.count(old_call) == 1, "call count: %d" % src.count(old_call)
src = src.replace(old_call, "coachHl(c.en, c.hl)", 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("patched generator")
