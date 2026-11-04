import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/tutorials.js', encoding='utf-8').read()
i = t.find('function openLesson(id)')
seg = t[i:i+2200]
print('has .catch:', '.catch' in seg)
for m in __import__('re').finditer(r'\.catch', seg):
    print(m.start(), seg[m.start():m.start()+120])
