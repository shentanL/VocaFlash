# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

# 在 sections = passages 之前，对第一篇 passage 清理导航杂讯
old = '''        passages.append({"type":"reading","title":f"Part I Section A Format I Passage {label}",
                         "passage":passage,"questions":qs})
    sections = passages'''
new = '''        passages.append({"type":"reading","title":f"Part I Section A Format I Passage {label}",
                         "passage":passage,"questions":qs})
    # 清理第一篇 passage 中的页面导航/Directions 杂讯：保留正文（从第一个完整英文句子开始）
    if passages:
        first = passages[0]["passage"]
        # 找到 Directions 后正文起点：通常以大写字母开头的长句
        m = re.search(r'([A-Z][A-Za-z][^\\n]{80,})', first)
        if m:
            passages[0]["passage"] = m.group(1)
    sections = passages'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('build4 patched')
