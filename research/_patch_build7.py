# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

old = '''            opts_m = list(re.finditer(r'(?:^|\\n)([A-D])[．.]\\s*(.*?)(?=(?:^|\\n)[A-D][．.]|\\Z)', body, re.S))
            opts = [(mm.group(1), mm.group(2)) for mm in opts_m]
            question = re.sub(r'(?:^|\\n)[A-D][．.].*', '', body).strip()'''
new = '''            # 选项区：从第一个 "A. " 开始（可能同行内联 A. xxx B. xxx）
            opts, question, tail = parse_choice_body(body)
            qs.append({'no': no, 'question': question,
                       'options': opts, 'answer': ''})
            if opts:
                tails.append(tail)
            continue'''
assert old in t, "block not found"
t = t.replace(old, new)

# 移除旧的 qs.append 行（原逻辑里已有）
old2 = '''            question = re.sub(r'(?:^|\\n)[A-D][．.].*', '', body).strip()
            qs.append({'no': no, 'question': question,
                       'options': {k: v.strip() for k,v in opts}, 'answer': ''})
            if opts_m:
                tails.append(body[opts_m[-1].end():].strip())'''
new2 = '''            pass'''
# 这个 old2 可能不匹配（因为上面已被替换），检查
if old2 in t:
    t = t.replace(old2, new2)

# 在 build_from_aipta 函数前插入 parse_choice_body 辅助函数
old3 = '''def build_from_aipta(year, trl_exam):'''
new3 = '''def parse_choice_body(body):
    """解析选择题 body -> (options_dict, question, tail)
    body 形如 ' question \\n______\\nA. xxx B. xxx\\nC. xxx D. xxx'
    支持全角．与半角.、同行内联与换行；tail 为选项区之后残留（下一篇正文）。
    """
    # 找到第一个选项起点
    m = re.search(r'(?:^|\\n)\\s*[A-D][．.]\\s*', body)
    if not m:
        return {}, body.strip(), ""
    opt_start = m.start()
    question = body[:opt_start].strip()
    optseg = body[opt_start:]
    # 按选项字母切分
    parts = re.split(r'\\s*([A-D])[．.]\\s*', optseg)
    # parts[0] 是空，然后 字母, 文本, 字母, 文本...
    opts = {}
    i = 1
    while i + 1 < len(parts):
        k = parts[i]
        if k in "ABCD":
            opts[k] = parts[i+1].strip()
        i += 2
    # tail: 最后一个选项文本中，如果还有多余内容（下一篇正文），截取
    tail = ""
    if opts and len(parts) >= 2:
        last = parts[-1]
        # 找正文起点：选项文本结尾通常无换行，正文紧跟
        # 简单策略：若最后文本含换行且换行后是大写长句，则 tail = 换行后内容
        nl = last.find('\\n')
        if nl >= 0:
            after = last[nl+1:].strip()
            if len(after) > 40:
                opts[parts[-2]] = last[:nl].strip()
                tail = after
    return opts, question, tail

def build_from_aipta(year, trl_exam):'''
assert old3 in t
t = t.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(t)
print('build7 patched')
