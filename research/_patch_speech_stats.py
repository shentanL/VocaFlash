# -*- coding: utf-8 -*-
p = r'backend/app/routers/speech.py'
t = open(p, encoding='utf-8').read()
old = '''    try:
        result = score_pronunciation(tmp_path, word, text, voice)
        result["word"] = word
        result["text"] = text
        result["voice"] = voice
        return result'''
new = '''    try:
        result = score_pronunciation(tmp_path, word, text, voice)
        result["word"] = word
        result["text"] = text
        result["voice"] = voice
        # 发音挑战落库（量化通关数据源：L1 音标地基）
        try:
            db = request.app.state.db
            if db is not None:
                db.record_speak_attempt()
        except Exception:
            pass
        return result'''
assert old in t
t = t.replace(old, new)
open(p, 'w', encoding='utf-8').write(t)
print('speech stats logged')
