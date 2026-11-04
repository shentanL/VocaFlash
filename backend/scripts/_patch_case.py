# -*- coding: utf-8 -*-
import io
P = r"app\core\tutorial.py"
src = io.open(P, encoding="utf-8").read()

# _opt_brief 里加原词大小写兜底
old_brief = '''    if lo in _OPT_BRIEF_PRON: return _OPT_BRIEF_PRON[lo]
    if lo in _OPT_BRIEF_QUANT: return _OPT_BRIEF_QUANT[lo]'''
new_brief = '''    if w in _OPT_BRIEF_PRON or lo in _OPT_BRIEF_PRON: return _OPT_BRIEF_PRON.get(w) or _OPT_BRIEF_PRON[lo]
    if lo in _OPT_BRIEF_QUANT: return _OPT_BRIEF_QUANT[lo]'''
assert old_brief in src
src = src.replace(old_brief, new_brief, 1)

# _opt_tag 里代词/疑问词等家族判断加 title 兜底
old_tag = '''    if a in _OPT_PRON or o in _OPT_PRON: return "代词格混用"
    if a in _OPT_CONJ or o in _OPT_CONJ: return "连词混淆"
    if a in _OPT_PREP or o in _OPT_PREP: return "介词混用"
    if a in _OPT_WH or o in _OPT_WH: return "疑问词混淆"
    if a in _OPT_QUANT or o in _OPT_QUANT: return "限定词混用"'''
new_tag = '''    if (a in _OPT_PRON or a.title() in _OPT_PRON) or (o in _OPT_PRON or o.title() in _OPT_PRON): return "代词格混用"
    if a in _OPT_CONJ or o in _OPT_CONJ: return "连词混淆"
    if a in _OPT_PREP or o in _OPT_PREP: return "介词混用"
    if a in _OPT_WH or o in _OPT_WH: return "疑问词混淆"
    if a in _OPT_QUANT or o in _OPT_QUANT: return "限定词混用"'''
assert old_tag in src
src = src.replace(old_tag, new_tag, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("patched case handling")
