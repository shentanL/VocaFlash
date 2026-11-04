import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/tutorials.js', encoding='utf-8').read()
i = t.find('function openLesson')
print('openLesson at', i)
print(t[i:i+500])
