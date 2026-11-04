# -*- coding: utf-8 -*-
"""合并构建 2017-2023 浙江专升本英语【完整卷】：
  现有库阅读卷(4阅读+七选五+选词+完形, 含答案) + aipta 篇章问答(56-60) + 现有库翻译写作卷(61-71)
输出: backend/app/data/exam_full_zj.json (仅浙江完整卷)
"""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

bank = json.load(open('backend/app/data/exam_bank.json', encoding='utf-8'))
saq_raw = json.load(open('research/saq_raw.json', encoding='utf-8'))

# SAQ 答案（根据 passage 推理，已人工核对原文）
SAQ_ANS = {
 "2017": {
   56: "on land",
   57: "a hard shell",
   58: "perseverance",
   59: "medicine",
   60: "Humans / Human beings",
 },
 "2018": {
   56: "A protein called amyloid beta.",
   57: "About 80 percent.",
   58: "The study could lead to a blood test for Alzheimer's.",
   59: "Memory loss.",
   60: "Scientists / Researchers in Japan and Australia.",
 },
 "2019": {
   56: "Windsor Castle",
   57: "No, it isn't.",
   58: "In 1855.",
   59: "a glimpse of royal life",
   60: "A noun.",
 },
 "2020": {
   56: "He quietly took her hand.",
   57: "A male orderly.",
   58: "A long recovery.",
   59: "To thank the orderly for his kindness.",
   60: "When they reached the operating room.",
 },
 "2021": {
   56: "It helps you fall asleep faster and sleep better.",
   57: "Yoga and tai chi.",
   58: "60 percent.",
   59: "By taking regular exercise / walking.",
   60: "Exercise / Physical activity.",
 },
 "2022": {
   56: "To test whether his wife had a hearing problem.",
   57: "Because she always answered / heard him.",
   58: "When he was right behind her.",
   59: "She read a newspaper.",
   60: "The wife.",
 },
 "2023": {
   56: "\"You are enough.\"",
   57: "remind others of their value",
   58: "In gas stations and grocery stores.",
   59: "Everybody needs something positive and a little bit of hope.",
   60: "Because they want to let people know they're loved.",
 },
}

def extract_banked_pool(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    seg = t[banked:p2]
    i = seg.find('\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-O])\.\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:15]

def extract_q7_pool(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    seg = t[f2:banked]
    i = seg.find('\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-G])\.\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:7]

def build_full(year):
    # 阅读卷
    reading_exam = next((e for e in bank if e.get('province')=='浙江'
                         and str(e.get('year'))==year and e.get('source','') in (
                             f'{year}_浙江_新迈', f'{year}_浙江_官网+希赛答案')), None)
    # 翻译写作卷
    trl_exam = next((e for e in bank if e.get('province')=='浙江'
                     and str(e.get('year'))==year and '翻译写作' in e.get('source','')), None)
    if reading_exam is None and year in ('2017','2018'):
        # 2017/2018 缺阅读卷：从 aipta 提取阅读部分
        return build_from_aipta(year, trl_exam)
    sections = []
    if reading_exam:
        sections += [dict(s) for s in reading_exam['sections']]
    # SAQ
    saq = saq_raw.get(year)
    if saq:
        sec = {"type":"saq","title":f"Part II Section B 篇章问答（Short Answer Questions）· {year} 真题",
               "passage":saq['passage'],
               "questions":[{"no":q['no'],"type":"saq","question":q['q'],"answer":SAQ_ANS.get(year,{}).get(q['no'],'')} for q in saq['questions']]}
        sections.append(sec)
    if trl_exam:
        sections += [dict(s) for s in trl_exam['sections']]
    # 统一用 aipta 池（保证 7/15 项且顺序正确）
    try:
        for s in sections:
            if "七选五" in s.get("title", ""):
                s["options"] = extract_q7_pool(year)
            if "选词" in s.get("title", ""):
                s["options"] = extract_banked_pool(year)
    except Exception:
        pass
    return {
        "source": f"{year}_浙江_完整卷",
        "year": int(year),
        "province": "浙江",
        "title": f"{year}年浙江省专升本《英语》真题（完整卷 · 题型全覆盖）",
        "sections": sections,
    }

def parse_choice_body(body):
    """解析选择题 body -> (options_dict, question, tail)
    body 形如 ' question \n______\nA. xxx B. xxx\nC. xxx D. xxx\ntail...'
    选项可能在同行内联（A. x B. y）或换行；tail = 选项区之后残留（下一篇正文）。
    """
    m = re.search(r'(?:^|\n)\s*[A-D][．.]\s*', body)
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
    matches = list(re.finditer(r'([A-D])[．.]\s*', optseg))
    for i, mm in enumerate(matches):
        k = mm.group(1)
        start = mm.end()
        end = matches[i+1].start() if i+1 < len(matches) else len(optseg)
        # 选项文本：从 start 到下一个选项或正文起点
        chunk = optseg[start:end]
        opts[k] = chunk.strip()
    if matches:
        # 最后一个选项文本可能混入下一篇正文：选项文本通常短(<80字)且以句点结尾，
        # 正文是长句。若最后一个 chunk 含换行且换行后是长内容，则正文从换行后开始。
        k = matches[-1].group(1)
        start = matches[-1].end()
        chunk = optseg[start:]
        tail = ""
        nl = chunk.find('\n')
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
    return opts, question, tail

def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta HTML 解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）
    用 <p> 段落边界可靠切分选项与正文（选项在 </p> 结束，正文在新 <p> 开始）。"""
    import html as _h
    raw = open(f'research/aipta_{year}.html', encoding='utf-8', errors='ignore').read()
    # 去掉 script/style
    raw = re.sub(r'<script.*?</script>', '', raw, flags=re.S)
    raw = re.sub(r'<style.*?</style>', '', raw, flags=re.S)
    # 段落标记：</p> -> 分隔符，<br> -> 换行
    raw = re.sub(r'<br\s*/?>', '\n', raw, flags=re.I)
    raw = re.sub(r'</p>', '\n', raw, flags=re.I)
    raw = re.sub(r'<[^>]+>', '', raw)
    t = _h.unescape(raw)
    t = re.sub(r'[ \t\u00a0]+', ' ', t)
    t = re.sub(r'\n\s*\n+', '\n', t)
    head_idx = t.find('选择题部分')
    if head_idx >= 0:
        t = t[head_idx:]
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    saq_start = t.find('Section B Short Answer')
    # 4 篇阅读：结构 = 正文1 | 题1-5 | 正文2 | 题6-10 | 正文3 | 题11-15 | 正文4 | 题16-20
    seg_read = t[:f2]
    q_pat = re.compile(r'\n(\d{1,2})、')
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
        for m in re.finditer(r'(\d{1,2})、(.*?)(?=\n\d{1,2}、|\Z)', qseg, re.S):
            no, body = int(m.group(1)), m.group(2)
            opts, question, tail = parse_choice_body(body)
            qs.append({'no': no, 'question': question, 'options': opts, 'answer': ''})
            if opts:
                tails.append(tail)
        if idx == 0:
            passage = seg_read[:s].strip()
            m = re.search(r'([A-Z][A-Za-z][^\n]{80,})', passage)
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
    q7_opts = re.findall(r'([A-G])[．.]\s*(.+?)(?=(?:\n[A-G][．.])|\Z)', q7_body, re.S)
    q7_passage = q7[:q7.find('A. ')] if 'A. ' in q7 else q7[:q7.find('A．')]
    sections.append({"type": "cloze", "title": "Part I Section A Format II 七选五（句意还原）",
                     "passage": q7_passage.strip(),
                     "options": [{"key": k, "text": v.strip()} for k, v in q7_opts][:7],
                     "questions": [{"no": n, "answer": ''} for n in range(21, 26)]})
    # 选词填空
    bseg = t[banked:p2]
    bi = bseg.find('A. ') if 'A. ' in bseg else bseg.find('A．')
    b_opts = re.findall(r'([A-O])[．.]\s*(.+?)(?=(?:\n[A-O][．.])|\Z)', bseg[bi:], re.S)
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
    for m in re.finditer(r'(\d{1,2})、(.*?)(?=\n\d{1,2}、|\Z)', c_body, re.S):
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



if __name__ == "__main__":
    out = []
    for year in ['2017','2018','2019','2020','2021','2022','2023']:
        e = build_full(year)
        out.append(e)
        total = sum(len(s.get('questions',[])) for s in e['sections'])
        types = [s['type'] for s in e['sections']]
        print(year, '| sections:', len(e['sections']), '| 总题数:', total, '|', types)
    json.dump(out, open('backend/app/data/exam_full_zj.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
    print('saved backend/app/data/exam_full_zj.json')
