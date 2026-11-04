# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()
old = '''    if matches:
        last_end = matches[-1].end()
        tail = optseg[last_end:].strip()
    return opts, question, tail'''
new = '''    if matches:
        # 最后一个选项文本可能混入下一篇正文：选项文本通常短(<80字)且以句点结尾，
        # 正文是长句。若最后一个 chunk 含换行且换行后是长内容，则正文从换行后开始。
        k = matches[-1].group(1)
        start = matches[-1].end()
        chunk = optseg[start:]
        tail = ""
        nl = chunk.find('\\n')
        if nl >= 0:
            after = chunk[nl+1:].strip()
            before = chunk[:nl].strip()
            if len(after) > 40:
                opts[k] = before
                tail = after
            else:
                tail = chunk.strip()
        else:
            tail = chunk.strip()
        if not tail and len(opts.get(k, "")) > 80:
            # 无换行且选项文本过长：无法可靠切分，保留选项文本本身
            pass
    return opts, question, tail'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('tail patched')
