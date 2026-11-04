# -*- coding: utf-8 -*-
import json, re
entries = json.load(open('_tmp_forms_entries.json','r',encoding='utf-8'))
# 去重：同 word 只保留第一个
seen = set(); uniq = []
for e in entries:
    if e['word'] in seen: continue
    seen.add(e['word']); uniq.append(e)
entries = uniq
for e in entries:
    if e['pos'] == 'a.': e['pos'] = 'adj.'

SPECIAL = {
    'die':'die','dead':'die','death':'die','dying':'die',
    'long':'long','length':'long',
    'strong':'strong','strength':'strong',
    'high':'high','height':'high',
    'wide':'wide','width':'wide',
    'deep':'deep','depth':'deep',
    'angry':'angry','anger':'angry','angrily':'angry',
    'hungry':'hungry','hunger':'hungry','hungrily':'hungry',
    'happy':'happy','happiness':'happy','happily':'happy',
    'choose':'choose','choice':'choose',
    'speak':'speak','speech':'speak','speaker':'speak',
    'sell':'sell','sale':'sell',
    'see':'see','sight':'see','sightseeing':'see',
    'sit':'sit','seat':'sit',
    'sleep':'sleep','asleep':'sleep','sleepy':'sleep',
    'tell':'tell','retell':'tell',
    'say':'say','saying':'say',
    'meet':'meet','meeting':'meet',
    'begin':'begin','beginning':'begin',
    'build':'build','building':'build','rebuild':'build',
    'know':'know','knowledge':'know',
    'fly':'fly','flight':'fly',
    'drive':'drive','driver':'drive',
    'write':'write','writer':'write',
    'forget':'forget','forgetful':'forget','unforgettable':'forget',
    'teach':'teach','teacher':'teach',
    'swim':'swim','swimmer':'swim','swimming':'swim',
    'read':'read','reader':'read','reading':'read',
    'love':'love','lovely':'love',
    'live':'live','alive':'live','lively':'live','living':'live',
    'america':'america','american':'america','american_':'america',
    'chemistry':'chemist','chemical':'chemist',
    'true':'true','truth':'true','truly':'true',
    'nature':'nature','natural':'nature','naturally':'nature','nation':'nation','national':'nation','nationality':'nation','native':'nation',
    'organize':'organize','organization':'organize','organiser':'organize',
    'apologize':'apology','apology':'apology',
    'explain':'explain','explanation':'explain',
    'pronounce':'pronounce','pronunciation':'pronounce',
    'describe':'describe','description':'describe',
    'produce':'produce','product':'produce','production':'produce','productive':'produce',
    'introduce':'introduce','introduction':'introduce',
    'translate':'translate','translation':'translate','translator':'translate',
    'compete':'compete','competition':'compete','competitor':'compete','competitive':'compete',
    'decide':'decide','decision':'decide','decisive':'decide','decisively':'decide',
    'succeed':'succeed','success':'succeed','successful':'succeed','successfully':'succeed',
    'fail':'fail','failure':'fail',
    'vary':'vary','various':'vary','variety':'vary',
    'science':'science','scientist':'science','scientific':'science',
    'music':'music','musical':'music','musician':'music',
    'person':'person','personal':'person','personally':'person',
    'educate':'educate','education':'educate','educational':'educate','educator':'educate',
    'electric':'electric','electricity':'electric','electrical':'electric','electronic':'electric',
}
def stem(w):
    w = w.lower()
    if w in SPECIAL: return {SPECIAL[w]}
    cands = {w}
    for p in ['un','dis','re','in','im','il','ir','mis','over','under','pre','non','inter','en','em']:
        if w.startswith(p) and len(w) > len(p)+3:
            cands.add(w[len(p):])
    rules = [
        ('ational','ate'), ('ition','ite'), ('ation','ate'), ('tion','te'), ('sion','de'), ('ion',''),
        ('ment',''), ('ness',''), ('ful',''), ('less',''), ('ous',''), ('ious',''), ('ive',''),
        ('al',''), ('ance',''), ('ence',''), ('ancy',''), ('ency',''), ('ity',''), ('ty',''),
        ('er',''), ('or',''), ('ar',''), ('ing',''), ('ed',''), ('ly',''), ('y',''),
        ('able',''), ('ible',''), ('ize',''), ('ise',''), ('ist',''), ('ian',''), ('ish',''),
        ('ship',''), ('hood',''), ('dom',''), ('th',''), ('age',''), ('ure',''),
        ('ese',''), ('an',''), ('en',''),
    ]
    for suf, rep in rules:
        minlen = 1 if suf == 'y' else 2
        if len(suf) >= minlen and w.endswith(suf) and len(w) - len(suf) >= 3:
            st = w[:-len(suf)] + rep
            cands.add(st)
            if suf != 'y': cands.add(st + 'e')
            if st.endswith('i'):
                cands.add(st[:-1]+'y'); cands.add(st[:-1])
            if suf == 'ing' and w.endswith('ying'):
                cands.add(w[:-3]+'ie')
            if suf == 'y' and len(w)-1 >= 3:
                cands.add(w[:-1])
    return {c for c in cands if len(c) >= 3}

result = []
stem_to_fam = {}
for e in entries:
    ss = stem(e['word'])
    found = None
    for s in ss:
        for fidx in stem_to_fam.get(s, []):
            if result[fidx]['letter'] == e['letter']:
                found = fidx; break
        if found is not None: break
    if found is None:
        fidx = len(result)
        result.append({'letter': e['letter'], 'words': [e]})
        for s in ss: stem_to_fam.setdefault(s, []).append(fidx)
    else:
        result[found]['words'].append(e)
        for s in ss: stem_to_fam.setdefault(s, []).append(found)

order = {'v.':0,'n.':1,'adj.':2,'adv.':3,'num.':4,'prep.':5,'conj.':6}
for f in result:
    ws = sorted(f['words'], key=lambda x:(order.get(x['pos'],9), len(x['word']), x['word']))
    f['words'] = ws
    f['base'] = ws[0]['word']; f['base_pos'] = ws[0]['pos']; f['base_zh'] = ws[0]['zh']
print('families:', len(result))
from collections import Counter
print(Counter(len(f['words']) for f in result))
singles = [f for f in result if len(f['words'])==1]
print('singletons:', len(singles))
print(', '.join(f['base'] for f in singles))
json.dump(result, open('_tmp_forms_families.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)

