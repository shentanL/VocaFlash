import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
full = json.load(open('backend/app/data/exam_full_zj.json', encoding='utf-8'))
for e in full:
    if e['year']==2018:
        for i,s in enumerate(e['sections'][:4]):
            print('===', i, s['title'], '===')
            print('PASSAGE head:', s['passage'][:100].replace(chr(10),' '))
            print('Q1:', s['questions'][0]['question'][:60])
            print('Qlast:', s['questions'][-1]['question'][:60])
            print()
        break
