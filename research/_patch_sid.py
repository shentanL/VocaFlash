# -*- coding: utf-8 -*-
p = r'backend/frontend/assets/practice.js'
t = open(p, encoding='utf-8').read()
old = '''  async function startExam(source, sid) {
    try {
      const sectionId = sid;
      const d = await apiPost("/api/practice/exams/session", { source, section_id: sid });
      kind = "exam"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;'''
new = '''  async function startExam(source, sectionId) {
    try {
      const d = await apiPost("/api/practice/exams/session", { source, section_id: sectionId });
      kind = "exam"; sid = d.session_id; questions = d.questions; total = d.total; qi = 0; answered = 0;'''
assert old in t
t = t.replace(old, new)
# 后续引用 sectionId 的 progressSave
old2 = '''      progressSave("practice", { kind: "exam", src: source, sid: sectionId, idx: 0, total: total });'''
assert old2 in t  # 已使用 sectionId 变量
open(p, 'w', encoding='utf-8', newline='').write(t)
print('sid patched')
