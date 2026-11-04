import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/practice.js', encoding='utf-8').read()
# 找 renderExamHome 和 showSections、startExam 调用链
for m in re.finditer(r'function renderExamHome|function showSections|async function startExam|function renderHome|renderHome\(\)|renderExamHome\(\)', t):
    print(m.start(), m.group(0))
print('--- 尾部 ---')
print(t[-400:])
