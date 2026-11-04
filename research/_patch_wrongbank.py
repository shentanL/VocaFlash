# -*- coding: utf-8 -*-
p = r'backend/app/core/wrongbank.py'
t = open(p, encoding='utf-8').read()

# 1) add_auto 加 context
old = '''    def add_auto(self, question: str, options: dict | None = None,
                 correct_answer: str = "", user_answer: str = "",
                 explanation: str = "", source_desc: str = "",
                 category: str = "") -> dict:
        """自动组卷/练习错题入库（按题干去重）。"""
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        with self._db._lock:
            row = self._db._conn.execute(
                "SELECT id, wrong_count FROM wrong_questions WHERE source_type='auto' AND question=?",
                (question,)).fetchone()
            if row:
                self._db._conn.execute(
                    "UPDATE wrong_questions SET wrong_count=wrong_count+1, user_answer=? ,"
                    " source_desc=?, category=?, last_wrong_at=datetime('now','localtime') WHERE id=?",
                    (user_answer, source_desc, category, row[0]))
                self._db._conn.commit()
                return self._get(row[0])
            cur = self._db._conn.execute(
                "INSERT INTO wrong_questions(source_type, source_desc, question, options, "
                " correct_answer, user_answer, explanation, category, wrong_count, "
                " last_wrong_at) VALUES(?,?,?,?,?,?,?,?,1, datetime('now','localtime'))",
                ("auto", source_desc, question, options_json, correct_answer,
                 user_answer, explanation, category))
            self._db._conn.commit()
            return self._get(cur.lastrowid)'''
new = '''    def add_auto(self, question: str, options: dict | None = None,
                 correct_answer: str = "", user_answer: str = "",
                 explanation: str = "", source_desc: str = "",
                 category: str = "", context: str = "") -> dict:
        """自动组卷/练习错题入库（按题干去重）。context 为题目原文/大题干材料。"""
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        with self._db._lock:
            row = self._db._conn.execute(
                "SELECT id, wrong_count FROM wrong_questions WHERE source_type='auto' AND question=?",
                (question,)).fetchone()
            if row:
                self._db._conn.execute(
                    "UPDATE wrong_questions SET wrong_count=wrong_count+1, user_answer=? ,"
                    " source_desc=?, category=?, context=?, last_wrong_at=datetime('now','localtime') WHERE id=?",
                    (user_answer, source_desc, category, context or "", row[0]))
                self._db._conn.commit()
                return self._get(row[0])
            cur = self._db._conn.execute(
                "INSERT INTO wrong_questions(source_type, source_desc, question, options, "
                " correct_answer, user_answer, explanation, category, context, wrong_count, "
                " last_wrong_at) VALUES(?,?,?,?,?,?,?,?,?,1, datetime('now','localtime'))",
                ("auto", source_desc, question, options_json, correct_answer,
                 user_answer, explanation, category, context or ""))
            self._db._conn.commit()
            return self._get(cur.lastrowid)'''
assert old in t, "add_auto block not found"
t = t.replace(old, new)

# 2) add_photo 加 context
old = '''    def add_photo(self, question: str, image_path: str, correct_answer: str = "",
                  explanation: str = "", category: str = "") -> dict:
        cur = self._db._exec(
            "INSERT INTO wrong_questions(source_type, source_desc, question, image_path, "
            " correct_answer, explanation, category, wrong_count, "
            " last_wrong_at) VALUES('photo','拍照上传',?,?,?,?,?,1, datetime('now','localtime'))",
            (question, image_path, correct_answer, explanation, category))
        return self._get(cur.lastrowid)'''
new = '''    def add_photo(self, question: str, image_path: str, correct_answer: str = "",
                  explanation: str = "", category: str = "", context: str = "",
                  options: dict | None = None) -> dict:
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        cur = self._db._exec(
            "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path, "
            " correct_answer, explanation, category, context, wrong_count, "
            " last_wrong_at) VALUES('photo','拍照上传',?,?,?,?,?,?,?,1, datetime('now','localtime'))",
            (question, options_json, image_path, correct_answer, explanation, category, context or ""))
        return self._get(cur.lastrowid)'''
assert old in t, "add_photo block not found"
t = t.replace(old, new)

# 3) add_manual 加 context
old = '''    def add_manual(self, question: str, correct_answer: str = "",
                   explanation: str = "", category: str = "",
                   options: dict | None = None, image_path: str = "") -> dict:
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        if image_path:
            # 拍照 OCR 预览后确认保存：保留图片 + 选项，走 photo 类型
            options_json = json.dumps(options, ensure_ascii=False) if options else ""
            cur = self._db._exec(
                "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path, "
                " correct_answer, explanation, category, wrong_count, "
                " last_wrong_at) VALUES('photo','拍照上传',?,?,?,?,?,?,1, datetime('now','localtime'))",
                (question, options_json, image_path, correct_answer, explanation, category))
        else:
            cur = self._db._exec(
                "INSERT INTO wrong_questions(source_type, question, options, correct_answer, explanation, "
                " category, wrong_count, last_wrong_at) "
                " VALUES('manual',?,?,?,?,?,1, datetime('now','localtime'))",
                (question, options_json, correct_answer, explanation, category))
        return self._get(cur.lastrowid)'''
new = '''    def add_manual(self, question: str, correct_answer: str = "",
                   explanation: str = "", category: str = "",
                   options: dict | None = None, image_path: str = "",
                   context: str = "") -> dict:
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        if image_path:
            # 拍照 OCR 预览后确认保存：保留图片 + 选项，走 photo 类型
            cur = self._db._exec(
                "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path, "
                " correct_answer, explanation, category, context, wrong_count, "
                " last_wrong_at) VALUES('photo','拍照上传',?,?,?,?,?,?,?,1, datetime('now','localtime'))",
                (question, options_json, image_path, correct_answer, explanation, category, context or ""))
        else:
            cur = self._db._exec(
                "INSERT INTO wrong_questions(source_type, question, options, correct_answer, explanation, "
                " category, context, wrong_count, last_wrong_at) "
                " VALUES('manual',?,?,?,?,?,?,1, datetime('now','localtime'))",
                (question, options_json, correct_answer, explanation, category, context or ""))
        return self._get(cur.lastrowid)'''
assert old in t, "add_manual block not found"
t = t.replace(old, new)

# 4) add_batch 加 context
old = '''            for it in items:
                q = (it.get("question") or "").strip()
                if not q:
                    continue
                opts = it.get("options") or None
                options_json = json.dumps(opts, ensure_ascii=False) if opts else ""
                cur = self._db._execute(
                    "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path,"
                    " correct_answer, explanation, category, wrong_count, last_wrong_at)"
                    " VALUES('photo','拍照上传',?,?,?,?,?,?,1, datetime('now','localtime'))",
                    (q, options_json, image_path, it.get("correct_answer", ""),
                     it.get("explanation", ""), it.get("category", "")))'''
new = '''            for it in items:
                q = (it.get("question") or "").strip()
                if not q:
                    continue
                opts = it.get("options") or None
                options_json = json.dumps(opts, ensure_ascii=False) if opts else ""
                cur = self._db._execute(
                    "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path,"
                    " correct_answer, explanation, category, context, wrong_count, last_wrong_at)"
                    " VALUES('photo','拍照上传',?,?,?,?,?,?,?,1, datetime('now','localtime'))",
                    (q, options_json, image_path, it.get("correct_answer", ""),
                     it.get("explanation", ""), it.get("category", ""), it.get("context", "")))'''
assert old in t, "add_batch block not found"
t = t.replace(old, new)

# 5) _row_to_dict 返回 context；list/get 查询补 context
old = '''        rows = self._db._conn.execute(
            f"SELECT id, source_type, source_desc, question, options, correct_answer, "
            f" user_answer, explanation, image_path, category, wrong_count, correct_count, "
            f" mastered, created_at, last_wrong_at FROM wrong_questions {where} "
            f" ORDER BY last_wrong_at DESC, id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset)).fetchall()'''
new = '''        rows = self._db._conn.execute(
            f"SELECT id, source_type, source_desc, question, options, correct_answer, "
            f" user_answer, explanation, image_path, category, context, wrong_count, correct_count, "
            f" mastered, created_at, last_wrong_at FROM wrong_questions {where} "
            f" ORDER BY last_wrong_at DESC, id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset)).fetchall()'''
assert old in t
t = t.replace(old, new)

old = '''        row = self._db._conn.execute(
            "SELECT id, source_type, source_desc, question, options, correct_answer, "
            " user_answer, explanation, image_path, category, wrong_count, correct_count, "
            " mastered, created_at, last_wrong_at FROM wrong_questions WHERE id=?",
            (wrong_id,)).fetchone()'''
new = '''        row = self._db._conn.execute(
            "SELECT id, source_type, source_desc, question, options, correct_answer, "
            " user_answer, explanation, image_path, category, context, wrong_count, correct_count, "
            " mastered, created_at, last_wrong_at FROM wrong_questions WHERE id=?",
            (wrong_id,)).fetchone()'''
assert old in t
t = t.replace(old, new)

old = '''    @staticmethod
    def _row_to_dict(r) -> dict:
        return {
            "id": r[0], "source_type": r[1], "source_desc": r[2], "question": r[3],
            "options": json.loads(r[4]) if r[4] else None,
            "correct_answer": r[5], "user_answer": r[6], "explanation": r[7],
            "image_path": r[8], "category": r[9], "wrong_count": r[10],
            "correct_count": r[11], "mastered": bool(r[12]),
            "created_at": r[13], "last_wrong_at": r[14],
        }'''
new = '''    @staticmethod
    def _row_to_dict(r) -> dict:
        return {
            "id": r[0], "source_type": r[1], "source_desc": r[2], "question": r[3],
            "options": json.loads(r[4]) if r[4] else None,
            "correct_answer": r[5], "user_answer": r[6], "explanation": r[7],
            "image_path": r[8], "category": r[9], "context": r[10] or "",
            "wrong_count": r[11], "correct_count": r[12], "mastered": bool(r[13]),
            "created_at": r[14], "last_wrong_at": r[15],
        }'''
assert old in t
t = t.replace(old, new)

open(p, 'w', encoding='utf-8').write(t)
print('wrongbank patched')
