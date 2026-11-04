# -*- coding: utf-8 -*-
import json, sqlite3, urllib.request, urllib.error
API = "http://127.0.0.1:8300"
# get 2 word ids from zhuanshengben
conn = sqlite3.connect('vocabflash.db')
ids = [r[0] for r in conn.execute("SELECT id FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='zhuanshengben') LIMIT 2").fetchall()]
conn.close()
print('word ids:', ids)

# start weak session
def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"})
    try:
        return json.load(urllib.request.urlopen(req))
    except urllib.error.HTTPError as e:
        return {"HTTP": e.code, "detail": e.read().decode('utf-8','ignore')}

d = post("/api/sessions/weak", {"word_ids": ids})
print('weak start:', d.get('session_id'), 'cards:', len(d.get('cards', [])))
sid = d['session_id']
# answer both correctly
for c in d['cards']:
    r = post("/api/sessions/%d/answer" % sid, {"word_id": c["word_id"], "quality": 5})
    print('answer', c['word_id'], '->', r.get('correct'), 'done', r.get('session_done'), 'next', (r.get('next_card') or {}).get('word_id'))
# finish
f = post("/api/sessions/%d/finish" % sid, {})
print('finish:', {k: f.get(k) for k in ('total','correct','wrong','new_learned')})
