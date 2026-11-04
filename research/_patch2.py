t = open(r'backend/scripts/build_2025_zj.py', encoding='utf-8').read()
start = t.find('"questions": [{"no": n, "type": t, "question": q, "chinese": c, "answer": a}')
end = t.find('},', start) + 2
new = '''"questions": (
        [{"no": n, "type": ty, "question": q, "chinese": c, "answer": a} for n, ty, q, c, a in TRANS_QS[:5]]
        + [{"no": n, "type": ty, "question": q, "answer": a} for n, ty, q, a in TRANS_QS[5:]]
    )},'''
assert start > 0 and end > start
t = t[:start] + new + t[end:]
open(r'backend/scripts/build_2025_zj.py', 'w', encoding='utf-8').write(t)
print('patched ok')
