import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/vocab.js', encoding='utf-8').read()
print('qs.get tab:', re.findall(r'qs\.get\("tab"\)', t))
print('tab values:', re.findall(r'tab\s*===?\s*"([^"]+)"', t)[:15])
print('tabs 定义:', re.findall(r'data-t="([^"]+)"', t)[:15])
print('词组/熟词:', [x for x in ['词组','熟词僻义','词根','变形'] if x in t])
# tutorials open
t2 = open(r'backend/frontend/assets/tutorials.js', encoding='utf-8').read()
print('tutorials open param:', re.findall(r'qs\.get\("open"\)|get\("open"\)', t2))
print('tutorials openTut:', re.findall(r'openTut|openTutorial|open\s*\(', t2)[:5])
