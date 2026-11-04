# -*- coding: utf-8 -*-
p = r'backend/app/routers/wrongs.py'
t = open(p, encoding='utf-8').read()
old = '''    return _svc(request).add_manual(body.question.strip(), body.correct_answer,
                                    body.explanation, body.category, body.options,
                                    body.image_path)'''
new = '''    return _svc(request).add_manual(body.question.strip(), body.correct_answer,
                                    body.explanation, body.category, body.options,
                                    body.image_path, body.context)'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('router2 patched')
