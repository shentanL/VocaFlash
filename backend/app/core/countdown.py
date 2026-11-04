# -*- coding: utf-8 -*-
"""考试倒计时服务：配置考试日期 + 剩余天数计算（ADHD 紧迫感可视化）。"""
from datetime import date, datetime
from typing import Optional


class ExamCountdownService:
    def __init__(self, db):
        self._db = db

    def list(self) -> list[dict]:
        rows = self._db._conn.execute(
            "SELECT id, name, exam_date, exam_type FROM exam_dates ORDER BY exam_date").fetchall()
        today = date.today()
        out = []
        for r in rows:
            d = date.fromisoformat(r[2])
            days = (d - today).days
            out.append({
                "id": r[0], "name": r[1], "exam_date": r[2], "exam_type": r[3],
                "days_left": days, "is_today": days == 0, "passed": days < 0,
            })
        return out

    def add(self, name: str, exam_date: str, exam_type: str = "other") -> dict:
        date.fromisoformat(exam_date)  # 校验格式
        cur = self._db._exec(
            "INSERT INTO exam_dates(name, exam_date, exam_type) VALUES(?,?,?)",
            (name, exam_date, exam_type))
        item = self.get(cur.lastrowid)
        return item

    def get(self, exam_id: int) -> Optional[dict]:
        row = self._db._conn.execute(
            "SELECT id, name, exam_date, exam_type FROM exam_dates WHERE id=?",
            (exam_id,)).fetchone()
        if not row:
            return None
        d = date.fromisoformat(row[2])
        days = (d - date.today()).days
        return {"id": row[0], "name": row[1], "exam_date": row[2], "exam_type": row[3],
                "days_left": days, "is_today": days == 0, "passed": days < 0}

    def delete(self, exam_id: int) -> bool:
        cur = self._db._exec("DELETE FROM exam_dates WHERE id=?", (exam_id,))
        return cur.rowcount > 0
