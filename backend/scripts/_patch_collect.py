# -*- coding: utf-8 -*-
"""study.py answer(): 打错/不认识/模糊 → 自动进生词库"""
import io

P = r"app\core\study.py"
src = io.open(P, encoding="utf-8").read()

old = '''        done = next_card is None

        res = {
            "correct": correct,
            "quality": quality,'''
new = '''        done = next_card is None

        # 打错/不认识/模糊（quality<5，即 1 或 3）→ 自动加入生词库
        collected = False
        if quality < 5:
            _w = (self.db.get_word_by_id(word_id) or {}).get("word", "")
            if _w:
                try:
                    _src = "拼写训练自动收录" if session["session_type"] == SessionType.SPELLING.value else "背单词自动收录"
                    self.db.collect_word(_w, source=_src)
                    collected = True
                except Exception:
                    collected = False

        res = {
            "correct": correct,
            "quality": quality,
            "collected": collected,'''
assert old in src
src = src.replace(old, new, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("patched answer()")
