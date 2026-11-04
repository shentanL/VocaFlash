import json, urllib.request, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
d = json.load(urllib.request.urlopen('http://127.0.0.1:8300/api/path/status', timeout=10))
print('=== 每关真实达标 ===')
for s in d['stages']:
    print('  L%d %s: %s/%s %s | done=%s' % (s['id'], s['title'], s['cur'], s['need'], s['unit'], s['done']))
