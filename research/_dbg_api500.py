import sys, io, json, urllib.request, traceback
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=10))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', errors='ignore')
        print("HTTP", e.code, ":", body[:500])
        raise
d = post('http://127.0.0.1:8300/api/practice/exams/session', {'source':'2025_浙江_官方完整卷','section_id':'2025_浙江_官方完整卷__4'})
print("session:", d['format'], "| pool in resp:", len(d.get('options',[])))
q0 = d['questions'][0]
print("q0:", q0['no'], "| options keys:", list(q0['options'].keys())[:8])
r = post('http://127.0.0.1:8300/api/practice/exams/session/%d/answer' % d['session_id'], {'question_no': q0['no'], 'choice': 'B'})
print("answer:", json.dumps(r, ensure_ascii=False)[:200])
