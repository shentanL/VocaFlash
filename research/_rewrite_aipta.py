# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

start = t.find('def build_from_aipta(year, trl_exam):')
assert start > 0
# 截断 build_from_aipta 到文件末尾（__main__ 前），重新写入干净版本
# 找 __main__
main_idx = t.find("if __name__ == \"__main__\":")
if main_idx < 0:
    main_idx = t.find("if __name__ == '__main__':")
head = t[:start]

new_func = '''def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta 文本解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）"""
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    head_idx = t.find('选择题部分')
    if head_idx >= 0:
        t = t[head_idx:]
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    saq_start = t.find('Section B Short Answer')
    # 4 篇阅读：结构 = 正文1 | 题1-5 | 正文2 | 题6-10 | 正文3 | 题11-15 | 正文4 | 题16-20
    seg_read = t[:f2]
    q_pat = re.compile(r'\\n(\\d{1,2})、')
    positions = [(int(m.group(1)), m.start()) for m in q_pat.finditer(seg_read)]
    def find_pos(n):
        for no, pos in positions:
            if no == n:
                return pos
        return None
    bounds = {n: find_pos(n) for n in (1, 6, 11, 16)}
    passages = []
    last_tail = ""
    for idx, (start_no, label) in enumerate([(1, 'One'), (6, 'Two'), (11, 'Three'), (16, 'Four')]):
        s = bounds[start_no]
        if s is None:
            continue
        e = bounds.get(start_no + 5) or len(seg_read)
        qseg = seg_read[s:e]
        qs = []
        tails = []
        for m in re.finditer(r'(\\d{1,2})、(.*?)(?=\\n\\d{1,2}、|\\Z)', qseg, re.S):
            no, body = int(m.group(1)), m.group(2)
            opts, question, tail = parse_choice_body(body)
            qs.append({'no': no, 'question': question, 'options': opts, 'answer': ''})
            if opts:
                tails.append(tail)
        if idx == 0:
            passage = seg_read[:s].strip()
            m = re.search(r'([A-Z][A-Za-z][^\\n]{80,})', passage)
            if m:
                passage = m.group(1)
        else:
            passage = last_tail
        last_tail = tails[-1] if tails else ""
        passages.append({"type": "reading", "title": f"Part I Section A Format I Passage {label}",
                         "passage": passage, "questions": qs})
    sections = passages
    # 七选五
    q7 = t[f2:banked]
    q7_body = q7[q7.find('A. '):] if 'A. ' in q7 else q7[q7.find('A．'):]
    q7_opts = re.findall(r'([A-G])[．.]\\s*(.+?)(?=(?:\\n[A-G][．.])|\\Z)', q7_body, re.S)
    q7_passage = q7[:q7.find('A. ')] if 'A. ' in q7 else q7[:q7.find('A．')]
    sections.append({"type": "cloze", "title": "Part I Section A Format II 七选五（句意还原）",
                     "passage": q7_passage.strip(),
                     "options": [{"key": k, "text": v.strip()} for k, v in q7_opts][:7],
                     "questions": [{"no": n, "answer": ''} for n in range(21, 26)]})
    # 选词填空
    bseg = t[banked:p2]
    bi = bseg.find('A. ') if 'A. ' in bseg else bseg.find('A．')
    b_opts = re.findall(r'([A-O])[．.]\\s*(.+?)(?=(?:\\n[A-O][．.])|\\Z)', bseg[bi:], re.S)
    b_passage = bseg[:bi]
    sections.append({"type": "cloze", "title": "Part I Section B 选词填空（Banked Cloze）",
                     "passage": b_passage.strip(),
                     "options": [{"key": k, "text": v.strip()} for k, v in b_opts][:15],
                     "questions": [{"no": n, "answer": ''} for n in range(26, 36)]})
    # 完形填空
    cseg = t[p2:saq_start]
    ci = cseg.find('36、')
    c_body = cseg[ci:]
    c_passage = cseg[:ci]
    c_qs = []
    for m in re.finditer(r'(\\d{1,2})、(.*?)(?=\\n\\d{1,2}、|\\Z)', c_body, re.S):
        no, body = int(m.group(1)), m.group(2)
        opts, question, _ = parse_choice_body(body)
        c_qs.append({'no': no, 'question': f'第 {no} 空', 'options': opts, 'answer': ''})
    sections.append({"type": "cloze", "title": "Part II Section A 完形填空（每空 4 选 1）",
                     "passage": c_passage.strip(), "questions": c_qs})
    # 篇章问答
    saq = saq_raw.get(year)
    if saq:
        sections.append({"type": "saq", "title": f"Part II Section B 篇章问答（Short Answer Questions）· {year} 真题",
                         "passage": saq['passage'],
                         "questions": [{"no": q['no'], "type": "saq", "question": q['q'],
                                        "answer": SAQ_ANS.get(year, {}).get(q['no'], '')} for q in saq['questions']]})
    if trl_exam:
        sections += [dict(s) for s in trl_exam['sections']]
    return {"source": f"{year}_浙江_完整卷", "year": int(year), "province": "浙江",
            "title": f"{year}年浙江省专升本《英语》真题（完整卷 · 题型全覆盖）", "sections": sections}


'''
# 若 __main__ 存在，保留
tail = "\n" + t[main_idx:] if main_idx > 0 else ""
t = head + new_func + tail
open(p, 'w', encoding='utf-8').write(t)
print('rewritten, len', len(t))
