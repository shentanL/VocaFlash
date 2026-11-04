import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
t = open(r'backend/frontend/assets/index.js', encoding='utf-8').read()
print("LINES:", len(t.split(chr(10))))
# 打印 renderMainCard 和 renderWordCard、renderCdBanner 完整
for fn in ['function renderMainCard', 'function renderWordCard', 'function renderCdBanner']:
    i = t.find(fn)
    j = t.find('\n  }', i)
    print('====', fn, '====')
    print(t[i:j+4])
    print()
