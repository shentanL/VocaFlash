# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

old = '''    # 每个 passage 正文 = 上一个题块结束 ~ 当前题块开始（第一个从开头到题1）
    bounds = {1: 0, 6: 0, 11: 0, 16: 0}
    for n in bounds:
        bounds[n] = find_pos(n)
    prev_end = 0
    passages = []
    for idx, (start_no, label) in enumerate([(1,'One'),(6,'Two'),(11,'Three'),(16,'Four')]):
        s = bounds[start_no]
        if s is None: continue
        e = bounds.get(start_no+5) or len(seg_read)
        # 正文起点：题号 1 的位置往前找最近的自然段起点（上一个题块的答案选项结束之后）
        passage = seg_read[prev_end:s].strip()
        prev_end = e
        qseg = seg_read[s:e]
        qs = []
        for m in re.finditer(r'(\\d{1,2})、(.*?)(?=\\n\\d{1,2}、|\\Z)', qseg, re.S):
            no, body = int(m.group(1)), m.group(2)
            # 解析选项 A．xxx B．xxx 或 A. xxx B. xxx
            opts = re.findall(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S)
            question = re.sub(r'[A-D][．.].*', '', body).strip()
            qs.append({'no': no, 'question': question,
                       'options': {k: v.strip() for k,v in opts}, 'answer': ''})
        passages.append({"type":"reading","title":f"Part I Section A Format I Passage {label}",
                         "passage":passage,"questions":qs})
    # 清理第一篇 passage 中的页面导航/Directions 杂讯：保留正文（从第一个完整英文句子开始）
    if passages:
        first = passages[0]["passage"]
        # 找到 Directions 后正文起点：通常以大写字母开头的长句
        m = re.search(r'([A-Z][A-Za-z][^\\n]{80,})', first)
        if m:
            passages[0]["passage"] = m.group(1)
    sections = passages'''
new = '''    # 结构：正文1 | 题1-5 | 正文2 | 题6-10 | 正文3 | 题11-15 | 正文4 | 题16-20
    # 题号 body 会延伸到下一个题号（可能包含下一篇正文开头），因此：
    #   - 正文1 = seg_read[0 : pos(1)]
    #   - 正文N(N>=2) = 上一个题号(5N-5) body 中最后一个选项之后的内容
    bounds = {n: find_pos(n) for n in (1,6,11,16)}
    passages = []
    for idx, (start_no, label) in enumerate([(1,'One'),(6,'Two'),(11,'Three'),(16,'Four')]):
        s = bounds[start_no]
        if s is None: continue
        e = bounds.get(start_no+5) or len(seg_read)
        qseg = seg_read[s:e]
        qs = []
        tails = []
        for m in re.finditer(r'(\\d{1,2})、(.*?)(?=\\n\\d{1,2}、|\\Z)', qseg, re.S):
            no, body = int(m.group(1)), m.group(2)
            opts_m = list(re.finditer(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S))
            opts = [(mm.group(1), mm.group(2)) for mm in opts_m]
            question = re.sub(r'[A-D][．.].*', '', body).strip()
            qs.append({'no': no, 'question': question,
                       'options': {k: v.strip() for k,v in opts}, 'answer': ''})
            if opts_m:
                tails.append(body[opts_m[-1].end():].strip())
        if idx == 0:
            passage = seg_read[:s].strip()
            # 清理导航：保留第一个以大写字母开头的长英文句
            m = re.search(r'([A-Z][A-Za-z][^\\n]{80,})', passage)
            if m:
                passage = m.group(1)
        else:
            # 上一题块最后一道题的 body 尾部即下一篇正文
            passage = tails[-1] if tails else ""
        passages.append({"type":"reading","title":f"Part I Section A Format I Passage {label}",
                         "passage":passage,"questions":qs})
    sections = passages'''
assert old in t, "passage split block not found"
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('build5 patched')
