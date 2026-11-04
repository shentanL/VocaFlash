# -*- coding: utf-8 -*-
p = r'backend/app/routers/wrongs.py'
t = open(p, encoding='utf-8').read()
old = '''class WrongAdd(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None
    image_path: str = ""'''
new = '''class WrongAdd(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None
    image_path: str = ""
    context: str = ""'''
assert old in t
t = t.replace(old, new)
old = '''class BatchItem(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None'''
new = '''class BatchItem(BaseModel):
    question: str
    correct_answer: str = ""
    explanation: str = ""
    category: str = ""
    options: dict | None = None
    context: str = ""'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('router patched')
