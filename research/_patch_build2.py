# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

# 让 2019-2023（有现有库）也走 aipta 池解析？不必。改为在 build_full 中统一用 aipta 解析七选五/选词池。
# 插入池解析辅助函数
old = '''def build_full(year):'''
new = '''def extract_banked_pool(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    seg = t[banked:p2]
    i = seg.find('\\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-O])\\.\\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:15]

def extract_q7_pool(year):
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    seg = t[f2:banked]
    i = seg.find('\\nA. ')
    if i < 0: i = seg.find('A. ')
    optseg = seg[i:]
    opts = re.findall(r'^([A-G])\\.\\s*(.+)$', optseg, re.M)
    return [{"key": k, "text": v.strip()} for k, v in opts][:7]

def build_full(year):'''
assert old in t
t = t.replace(old, new, 1)

# 在 build_full 的 sections 组装后，统一修正七选五/选词池
old2 = '''    return {
        "source": f"{year}_浙江_完整卷",
        "year": int(year),
        "province": "浙江",
        "title": f"{year}年浙江省专升本《英语》真题（完整卷 · 题型全覆盖）",
        "sections": sections,
    }

def build_from_aipta(year, trl_exam):'''
new2 = '''    # 统一用 aipta 池（保证 7/15 项且顺序正确）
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

def build_from_aipta(year, trl_exam):'''
assert old2 in t
t = t.replace(old2, new2)

open(p, 'w', encoding='utf-8').write(t)
print('build2 patched')
