import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/app.js', encoding='utf-8').read()
i = t.find('function emptyState')
print(t[i:i+400])
