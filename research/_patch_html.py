# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

# 在 build_from_aipta 开头改用 html 源（保留段落结构）
old = '''def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta 文本解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）"""
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    head_idx = t.find('选择题部分')
    if head_idx >= 0:
        t = t[head_idx:]'''
new = '''def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta HTML 解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）
    用 <p> 段落边界可靠切分选项与正文（选项在 </p> 结束，正文在新 <p> 开始）。"""
    import html as _h
    raw = open(f'research/aipta_{year}.html', encoding='utf-8', errors='ignore').read()
    # 去掉 script/style
    raw = re.sub(r'<script.*?</script>', '', raw, flags=re.S)
    raw = re.sub(r'<style.*?</style>', '', raw, flags=re.S)
    # 段落标记：</p> -> 分隔符，<br> -> 换行
    raw = re.sub(r'<br\\s*/?>', '\\n', raw, flags=re.I)
    raw = re.sub(r'</p>', '\\n', raw, flags=re.I)
    raw = re.sub(r'<[^>]+>', '', raw)
    t = _h.unescape(raw)
    t = re.sub(r'[ \\t\\u00a0]+', ' ', t)
    t = re.sub(r'\\n\\s*\\n+', '\\n', t)
    head_idx = t.find('选择题部分')
    if head_idx >= 0:
        t = t[head_idx:]'''
assert old in t
t = t.replace(old, new)

# parse_choice_body: 用段落边界切分 —— 选项区到第一个非选项段落
old2 = '''def parse_choice_body(body):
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
    # tail: 选项区之后残留的内容 = 下一篇正文（aipta 结构：题目选项后紧跟下一篇 passage 正文）
    tail = ""
    if opts:
        # 用选项正则重新定位最后一个选项的结束位置
        last_m = None
        for mm in re.finditer(r'[A-D][．.]\\s*', optseg):
            last_m = mm
        if last_m:
            tail = optseg[last_m.end():].strip()
    return opts, question, tail'''
new2 = '''def parse_choice_body(body):
    """解析选择题 body -> (options_dict, question, tail)
    body 形如 ' question \\n______\\nA. xxx B. xxx\\nC. xxx D. xxx\\ntail...'
    选项可能在同行内联（A. x B. y）或换行；tail = 选项区之后残留（下一篇正文）。
    """
    m = re.search(r'(?:^|\\n)\\s*[A-D][．.]\\s*', body)
    if not m:
        return {}, body.strip(), ""
    opt_start = m.start()
    question = body[:opt_start].strip()
    optseg = body[opt_start:]
    # 找选项区结束：最后一个 [A-D][．.] 选项的文本结束。
    # 选项文本以句点/换行后的大写正文为界；启发式：收集所有 [A-D] 选项，最后一个选项文本截到
    # 下一个非选项行（以大写字母开头的长句）为止。
    opts = {}
    pos = 0
    tail = ""
    matches = list(re.finditer(r'([A-D])[．.]\\s*', optseg))
    for i, mm in enumerate(matches):
        k = mm.group(1)
        start = mm.end()
        end = matches[i+1].start() if i+1 < len(matches) else len(optseg)
        # 选项文本：从 start 到下一个选项或正文起点
        chunk = optseg[start:end]
        opts[k] = chunk.strip()
    if matches:
        last_end = matches[-1].end()
        tail = optseg[last_end:].strip()
    return opts, question, tail'''
assert old2 in t
t = t.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(t)
print('html patched')
