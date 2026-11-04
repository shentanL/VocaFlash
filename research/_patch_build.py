# -*- coding: utf-8 -*-
p = r'backend/scripts/build_full_zj_papers.py'
t = open(p, encoding='utf-8').read()

# 1) 在 build_from_aipta 开头加 passage 清理与方向标记定位
old = '''def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta 文本解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）"""
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    # 分割区块
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    saq_start = t.find('Section B Short Answer')
    p3 = t.find('Part Ⅲ Translation') if 'Part Ⅲ Translation' in t else t.find('Part III Translation')
    # 4 篇阅读: 从开始到 f2
    seg_read = t[:f2]'''
new = '''def build_from_aipta(year, trl_exam):
    """2017/2018 从 aipta 文本解析阅读部分（Passage1-4 + 七选五 + 选词 + 完形）"""
    t = open(f'research/aipta_{year}.txt', encoding='utf-8').read()
    # 清理页面导航杂讯：找到第一个 Directions 后正文起点
    # 先去掉顶部导航（"爱真题" 到 "选择题部分" 之间的内容）
    head_idx = t.find('选择题部分')
    if head_idx >= 0:
        t = t[head_idx:]
    # 分割区块
    f2 = t.find('Format Ⅱ')
    banked = t.find('Section B Banked Cloze')
    p2 = t.find('Part Ⅱ Integrated Testing')
    saq_start = t.find('Section B Short Answer')
    p3 = t.find('Part Ⅲ Translation') if 'Part Ⅲ Translation' in t else t.find('Part III Translation')
    # 4 篇阅读: 从开始到 f2
    seg_read = t[:f2]
    # 去掉 Directions 说明，正文从第一篇开头开始
    dir_idx = seg_read.rfind('Directions:')
    if dir_idx >= 0:
        after_dir = seg_read[dir_idx:]
        # 找 Directions 段结束（下一个空行或"Passage"前）
        body_start = after_dir.find('\\n\\n')
        if body_start >= 0:
            seg_read = seg_read[:dir_idx] + after_dir[body_start:]'''
assert old in t
t = t.replace(old, new)

# 2) 阅读选项解析支持 全角． 和 半角.
old2 = '''            # 解析选项 A．xxx B．xxx
            opts = re.findall(r'([A-D])．(.*?)(?=[A-D]．|\\Z)', body, re.S)
            question = re.sub(r'[A-D]．.*', '', body).strip()'''
new2 = '''            # 解析选项 A．xxx B．xxx 或 A. xxx B. xxx
            opts = re.findall(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S)
            question = re.sub(r'[A-D][．.].*', '', body).strip()'''
assert old2 in t
t = t.replace(old2, new2)

# 3) 完形选项同样支持双分隔符
old3 = '''        opts = re.findall(r'([A-D])．(.*?)(?=[A-D]．|\\Z)', body, re.S)'''
new3 = '''        opts = re.findall(r'([A-D])[．.](.*?)(?=[A-D][．.]|\\Z)', body, re.S)'''
assert old3 in t
t = t.replace(old3, new3)

open(p, 'w', encoding='utf-8').write(t)
print('build patched')
