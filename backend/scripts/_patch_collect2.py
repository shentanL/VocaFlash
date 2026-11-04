# -*- coding: utf-8 -*-
"""db.py 加 collect_word_by_id；study.py answer 改用它"""
import io

P = r"app\db.py"
src = io.open(P, encoding="utf-8").read()

old = '''    def mark_collected(self, word_id: int, source: str = "") -> None:'''
new = '''    def collect_word_by_id(self, word_id: int, source: str = "") -> dict:
        """按 word_id 收藏生词（自动收录用）：词库内标记 collected，保留 SM-2 进度。"""
        w = (self.get_word_by_id(word_id) or {}).get("word", "")
        if not w:
            return {"word": "", "collected": False, "status": "单词不存在"}
        rs = self.get_review_state(word_id)
        if rs is None:
            today = date.today().isoformat()
            self.upsert_review_state(word_id, 0, 0, DEFAULT_EASE, today, 0, 0, 0)
            rs = self.get_review_state(word_id)
        if rs and rs.get("collected"):
            return {"word": w, "collected": False, "status": "已在生词本/复习中"}
        self.mark_collected(word_id, source)
        return {"word": w, "collected": True, "status": "已加入生词本"}

    def mark_collected(self, word_id: int, source: str = "") -> None:'''
assert old in src
src = src.replace(old, new, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(src)
print("db.py patched")

P2 = r"app\core\study.py"
src2 = io.open(P2, encoding="utf-8").read()
old2 = '''        if quality < 5:
            _w = (self.db.get_word_by_id(word_id) or {}).get("word", "")
            if _w:
                try:
                    _src = "拼写训练自动收录" if session["session_type"] == SessionType.SPELLING.value else "背单词自动收录"
                    self.db.collect_word(_w, source=_src)
                    collected = True
                except Exception:
                    collected = False'''
new2 = '''        if quality < 5:
            try:
                _src = "拼写训练自动收录" if session["session_type"] == SessionType.SPELLING.value else "背单词自动收录"
                _r = self.db.collect_word_by_id(word_id, source=_src)
                collected = bool(_r.get("collected"))
            except Exception:
                collected = False'''
assert old2 in src2
src2 = src2.replace(old2, new2, 1)
io.open(P2, "w", encoding="utf-8", newline="\n").write(src2)
print("study.py patched")
