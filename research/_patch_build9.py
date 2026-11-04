# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

old = '''    bounds = {n: find_pos(n) for n in (1,6,11,16)}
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
            # 选项区：从第一个 "A. " 开始（可能同行内联 A. xxx B. xxx）
            opts, question, tail = parse_choice_body(body)
            qs.append({'no': no, 'question': question,
                       'options': opts, 'answer': ''})
            if opts:
                tails.append(tail)
            continue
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
new = '''    bounds = {n: find_pos(n) for n in (1,6,11,16)}
    passages = []
    last_tail = ""  # 上一个 passage 最后一道题的 tail（即本篇正文）
    for idx, (start_no, label) in enumerate([(1,'One'),(6,'Two'),(11,'Three'),(16,'Four')]):
        s = bounds[start_no]
        if s is None: continue
        e = bounds.get(start_no+5) or len(seg_read)
        qseg = seg_read[s:e]
        qs = []
        tails = []
        for m in re.finditer(r'(\\d{1,2})、(.*?)(?=\\n\\d{1,2}、|\\Z)', qseg, re.S):
            no, body = int(m.group(1)), m.group(2)
            opts, question, tail = parse_choice_body(body)
            qs.append({'no': no, 'question': question,
                       'options': opts, 'answer': ''})
            if opts:
                tails.append(tail)
        if idx == 0:
            passage = seg_read[:s].strip()
            # 清理导航：保留第一个以大写字母开头的长英文句
            m = re.search(r'([A-Z][A-Za-z][^\\n]{80,})', passage)
            if m:
                passage = m.group(1)
        else:
            # 本篇正文 = 上一个 passage 最后一道题的 tail
            passage = last_tail
        last_tail = tails[-1] if tails else ""
        passages.append({"type":"reading","title":f"Part I Section A Format I Passage {label}",
                         "passage":passage,"questions":qs})
    sections = passages'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('build9 patched')
