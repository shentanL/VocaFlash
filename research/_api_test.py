import sys, io, json, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=10))
d = post('http://127.0.0.1:8300/api/practice/exams/session', {'source':'2025_浙江_官方完整卷','section_id':'2025_浙江_官方完整卷__4'})
print('session format:', d['format'], '| q0 no:', d['questions'][0]['no'], '| q0 answer:', d['questions'][0].get('answer'))
r = post('http://127.0.0.1:8300/api/practice/exams/session/%d/answer' % d['session_id'], {'question_no': d['questions'][0]['no'], 'choice':'B'})
print('answer res:', json.dumps(r, ensure_ascii=False)[:250])
