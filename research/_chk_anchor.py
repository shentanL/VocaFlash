import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'research/aipta_2018.html', encoding='utf-8', errors='ignore').read()
for kw in ['Passage Two', 'Passage 2', 'PassageTwo', 'Passage Two\n', '文章2', '第二篇']:
    print(kw, t.count(kw))
# 找 D. subjective 上下文（html 形式）
i = t.find('subjective')
if i>=0:
    print(repr(t[max(0,i-300):i+200]))
