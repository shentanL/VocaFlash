t = open(r'backend/scripts/build_2025_zj.py', encoding='utf-8').read()
start = t.find('"questions":[{"no":n,"type":t,"question":q,"chinese":c,"answer":a}')
end = t.find('},', start) + 2
new = '''"questions": [{"no": n, "type": t, "question": q, "chinese": c, "answer": a} for n, t, q, c, a in [(x[0], x[1], x[2], x[3], x[4]) for x in TRANS_QS]]},'''
assert start > 0 and end > start
t = t[:start] + new + t[end:]
open(r'backend/scripts/build_2025_zj.py', 'w', encoding='utf-8').write(t)
print('patched ok')
