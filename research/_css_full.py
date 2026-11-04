import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/app.css', encoding='utf-8').read()
# 打印 43000-44700 区间（path 相关）
print(t[42900:44700])
