# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

old = '''    # 用题号 1-20 切分 passage 边界（Passage 边界为问题 1,6,11,16）
    q_pat = re.compile(r'\\n(\\d{1,2})、')
    positions = [(int(m.group(1)), m.start()) for m in q_pat.finditer(seg_read)]
    # 找每个 passage 的起始（题号 1/6/11/16）
    def find_pos(n):
        for no,pos in positions:
            if no==n: return pos
        return None
    passages = []
    for start_no, label in [(1,'One'),(6,'Two'),(11,'Three'),(16,'Four')]:
        s = find_pos(start_no)
        e = find_pos(start_no+5) or len(seg_read)
        if s is None: continue
        passage = seg_read[:s].strip()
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
    sections = passages'''
new = '''    # 用题号 1-20 切分 passage 边界（Passage 边界为问题 1,6,11,16）
    # aipta 文本结构：Passage1正文 + 题1-5 + Passage2正文 + 题6-10 + Passage3正文 + 题11-15 + Passage4正文 + 题16-20
    q_pat = re.compile(r'\\n(\\d{1,2})、')
    positions = [(int(m.group(1)), m.start()) for m in q_pat.finditer(seg_read)]
    def find_pos(n):
        for no,pos in positions:
            if no==n: return pos
        return None
    # 每个 passage 正文 = 上一个题块结束 ~ 当前题块开始（第一个从开头到题1）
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
    sections = passages'''
assert old in t, "passage split block not found"
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('build3 patched')
