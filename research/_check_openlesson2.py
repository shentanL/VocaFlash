import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/tutorials.js', encoding='utf-8').read()
# 找 openLesson 结尾的 catch
i = t.find('function openLesson(id)')
j = t.find('function ', i+10)
seg = t[i:j if j>0 else i+2500]
print(seg[-600:])
