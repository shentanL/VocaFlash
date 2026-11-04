import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from app.core.practice import PracticeService
svc = PracticeService()
e = next(x for x in svc._exam_bank if x['source']=='2025_浙江_官方完整卷')
for i,s in enumerate(e['sections']):
    sid = f'2025_浙江_官方完整卷__{i}'
    sess = svc.start_exam('2025_浙江_官方完整卷', section_id=sid)
    q0 = sess['questions'][0]
    title = s.get('title','')[:36]
    print(i, s['type'], '|', title, '| fmt=', sess['format'], '| qs=', len(sess['questions']))
