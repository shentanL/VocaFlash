# -*- coding: utf-8 -*-
"""错题库服务：拍照上传 / 自动组卷错题入库 / 错题重练。

入库规则:
  1. auto   —— 自动组卷/练习中答错的题自动入库（按题干去重，重复错题 wrong_count+1）
  2. photo  —— 拍照上传（保存图片 + 题干，可补答案/解析）
  3. manual —— 手动添加

重练: 答对 correct_count+1（连续答对 2 次 → mastered，移出待练队列）;
      答错 wrong_count+1 并刷新 last_wrong_at（重回队列头部）。
"""
import json
import logging

logger = logging.getLogger(__name__)
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Optional

_MASTER_THRESHOLD = 2  # 连续答对次数达阈值 → 标记已掌握


class WrongBankService:
    def __init__(self, db, upload_dir: str | Path | None = None):
        self._db = db
        self._upload_dir = Path(upload_dir) if upload_dir else None
        # 同一题不累加：历史已累加的错误次数一次性重置为 1
        try:
            self._db._exec("UPDATE wrong_questions SET wrong_count=1 WHERE wrong_count>1")
            self._db._commit()
        except Exception:
            logger.debug("历史错题计数归一失败(幂等,可下次重试)", exc_info=True)

    # ---------- 入库 ----------

    def add_auto(self, question: str, options: dict | None = None,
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
                # 同一题只记一次，不累加错误次数（wrong_count 保持首次=1）
                self._db._conn.execute(
                    "UPDATE wrong_questions SET user_answer=?,"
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
            return self._get(cur.lastrowid)

    def add_photo(self, question: str, image_path: str, correct_answer: str = "",
                  explanation: str = "", category: str = "", context: str = "",
                  options: dict | None = None) -> dict:
        options_json = json.dumps(options, ensure_ascii=False) if options else ""
        cur = self._db._exec(
            "INSERT INTO wrong_questions(source_type, source_desc, question, options, image_path, "
            " correct_answer, explanation, category, context, wrong_count, "
            " last_wrong_at) VALUES('photo','拍照上传',?,?,?,?,?,?,?,1, datetime('now','localtime'))",
            (question, options_json, image_path, correct_answer, explanation, category, context or ""))
        return self._get(cur.lastrowid)

    def add_manual(self, question: str, correct_answer: str = "",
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
        return self._get(cur.lastrowid)


    def add_batch(self, items: list[dict], image_path: str = "") -> list[dict]:
        """拍照多题批量入库：一次事务写入全部题目（同一张图片），返回入库后的完整记录。"""
        out = []
        try:
            for it in items:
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
                     it.get("explanation", ""), it.get("category", ""), it.get("context", "")))
                out.append(self._get(cur.lastrowid))
            self._db._commit()
        except Exception:
            self._db._rollback()
            raise
        return out

    # ---------- 查询 ----------

    def list(self, mastered: Optional[int] = None, source_type: Optional[str] = None,
             category: Optional[str] = None, reason: Optional[str] = None,
             source_desc: Optional[str] = None, limit: int = 100,
             offset: int = 0) -> list[dict]:
        cond, params = [], []
        if mastered is not None:
            cond.append("mastered=?")
            params.append(mastered)
        if source_type:
            cond.append("source_type=?")
            params.append(source_type)
        if category:
            cond.append("category LIKE ?")
            params.append(f"%{category}%")
        if reason:
            cond.append("reason=?")
            params.append(reason)
        if source_desc:
            cond.append("source_desc=?")
            params.append(source_desc)
        where = ("WHERE " + " AND ".join(cond)) if cond else ""
        rows = self._db._conn.execute(
            f"SELECT id, source_type, source_desc, question, options, correct_answer, "
            f" user_answer, explanation, image_path, category, context, wrong_count, correct_count, "
            f" mastered, created_at, last_wrong_at, reason, last_correct_date"
            f" FROM wrong_questions {where} "
            f" ORDER BY (SELECT COUNT(*) FROM miss_events e WHERE e.wrong_id=wrong_questions.id) DESC,"
            f" last_wrong_at DESC, id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset)).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get(self, wrong_id: int) -> Optional[dict]:
        return self._get(wrong_id)

    def set_reason(self, wrong_id: int, reason: str) -> bool:
        """P1-5 错因归因: 词不认识 / 语法不会 / 逻辑没懂 / 粗心 (空=清除)。"""
        cur = self._db._exec(
            "UPDATE wrong_questions SET reason=? WHERE id=?", (reason.strip(), wrong_id))
        return cur.rowcount > 0

    def count(self, mastered: Optional[int] = None, category: Optional[str] = None,
              source_desc: Optional[str] = None) -> int:
        cond, params = [], []
        if mastered is not None:
            cond.append("mastered=?")
            params.append(mastered)
        if category:
            cond.append("category LIKE ?")
            params.append(f"%{category}%")
        if source_desc:
            cond.append("source_desc=?")
            params.append(source_desc)
        where = ("WHERE " + " AND ".join(cond)) if cond else ""
        return self._db._conn.execute(
            f"SELECT COUNT(*) FROM wrong_questions {where}", params).fetchone()[0]

    def category_stats(self) -> "list[dict]":
        """薄弱网·考点聚合: 错题按考点(category)统计, 待练数降序。

        用途: P1-1 考点薄弱榜(哪个考点错最多 = 补课优先级)。
        空 category 归为「未分类」垫底, mastered 单列供掌握度展示。
        """
        rows = self._db._conn.execute(
            "SELECT COALESCE(NULLIF(category, ''), '未分类'),"
            " COUNT(*), SUM(CASE WHEN mastered=1 THEN 1 ELSE 0 END)"
            " FROM wrong_questions GROUP BY 1"
            " ORDER BY COUNT(*) DESC").fetchall()
        out = []
        for name, total, mastered_n in rows:
            out.append({"category": name, "total": total,
                        "unmastered": total - (mastered_n or 0),
                        "mastered": mastered_n or 0})
        return out

    # ---------- 重练 ----------

    def answer(self, wrong_id: int, choice: str) -> dict:
        """错题重练：答对累计 correct_count，连续 2 次答对 → mastered；
        答错 wrong_count+1 并刷新 last_wrong_at。"""
        item = self._get(wrong_id)
        if item is None:
            raise ValueError(f"错题不存在: {wrong_id}")
        if item["options"] and choice not in item["options"]:
            raise ValueError(f"非法选项: {choice}")
        correct = choice == item["correct_answer"]
        today = date.today().isoformat()
        if correct:
            # WP8：两次正确必须在不同天；同日重复点击不推进掌握
            last_ok = str(item.get("last_correct_date") or "")
            if last_ok == today:
                new_cc = item["correct_count"]
                mastered = item["mastered"]
            else:
                new_cc = item["correct_count"] + 1
                mastered = 1 if new_cc >= _MASTER_THRESHOLD else item["mastered"]
                self._db._exec(
                    "UPDATE wrong_questions SET correct_count=?, mastered=?,"
                    " last_correct_date=? WHERE id=?",
                    (new_cc, mastered, today, wrong_id))
            if last_ok == today:
                self._db._exec(
                    "UPDATE wrong_questions SET correct_count=?, mastered=? WHERE id=?",
                    (new_cc, mastered, wrong_id))
        else:
            # 重练答错也不累加：重置连续正确、记录 miss_event、回到队列头部
            self._db._exec(
                "INSERT INTO miss_events(wrong_id, user_answer) VALUES(?,?)",
                (wrong_id, choice))
            self._db._exec(
                "UPDATE wrong_questions SET correct_count=0, last_correct_date='', "
                " user_answer=?, last_wrong_at=datetime('now','localtime'), "
                " mastered=0 WHERE id=?",
                (choice, wrong_id))
        updated = self._get(wrong_id)
        return {
            "correct": correct, "your_answer": choice,
            "correct_answer": item["correct_answer"],
            "explanation": item["explanation"],
            "mastered": bool(updated["mastered"]),
            "wrong_count": updated["wrong_count"],
            "correct_count": updated["correct_count"],
        }

    def delete(self, wrong_id: int) -> bool:
        cur = self._db._exec("DELETE FROM wrong_questions WHERE id=?", (wrong_id,))
        return cur.rowcount > 0

    def save_photo(self, file_bytes: bytes, ext: str = ".jpg") -> str:
        """保存拍照图片，返回相对路径（uploads/wrongs/<uuid>.<ext>）。"""
        if self._upload_dir is None:
            return ""
        sub = self._upload_dir / "wrongs"
        sub.mkdir(parents=True, exist_ok=True)
        name = f"{uuid.uuid4().hex}{ext}"
        (sub / name).write_bytes(file_bytes)
        return f"uploads/wrongs/{name}"

    # ---------- 内部 ----------

    def _get(self, wrong_id: int) -> Optional[dict]:
        row = self._db._conn.execute(
            "SELECT id, source_type, source_desc, question, options, correct_answer, "
            " user_answer, explanation, image_path, category, context, wrong_count, correct_count, "
            " mastered, created_at, last_wrong_at, reason, last_correct_date"
            " FROM wrong_questions WHERE id=?",
            (wrong_id,)).fetchone()
        if row is None:
            return None
        return WrongBankService._row_to_dict(row)

    @staticmethod
    def _row_to_dict(r) -> dict:
        return {
            "id": r[0], "source_type": r[1], "source_desc": r[2], "question": r[3],
            "options": json.loads(r[4]) if r[4] else None,
            "correct_answer": r[5], "user_answer": r[6], "explanation": r[7],
            "image_path": r[8], "category": r[9], "context": r[10] or "",
            "wrong_count": r[11], "correct_count": r[12], "mastered": bool(r[13]),
            "created_at": r[14], "last_wrong_at": r[15], "reason": (r[16] or "") if len(r) > 16 else "",
            "last_correct_date": (r[17] or "") if len(r) > 17 else "",
        }
