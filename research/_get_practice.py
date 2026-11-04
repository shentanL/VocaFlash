import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/practice.js', encoding='utf-8').read()
lines = t.split('\n')
# 找 renderExamHome 定义行号
for i, l in enumerate(lines):
    if 'function renderExamHome' in l:
        print('renderExamHome at line', i+1)
        for j in range(i, min(i+45, len(lines))):
            print(j+1, lines[j])
        break
