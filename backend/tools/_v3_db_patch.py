# -*- coding: utf-8 -*-
import pathlib

p = pathlib.Path('app/db.py')
s = p.read_text(encoding='utf-8')

anchor = "        # V2.1 抽词可观测性（2026-12-05）：每张卡的选择原因 + 会话规则版本。"
add = '''        # V3 能力模型（2026-12-05）：四维能力事件 / 聚合 / 延迟验证。
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS ability_events(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              word_id INTEGER,
              dim TEXT NOT NULL,
              mode TEXT DEFAULT '',
              correct INTEGER DEFAULT 0,
              quality INTEGER DEFAULT 0,
              ts TEXT DEFAULT '',
              source TEXT DEFAULT '',
              meta TEXT DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_ability_word_dim ON ability_events(word_id, dim);
            CREATE INDEX IF NOT EXISTS idx_ability_dim_ts ON ability_events(dim, ts);
            CREATE TABLE IF NOT EXISTS word_ability(
              word_id INTEGER NOT NULL,
              dim TEXT NOT NULL,
              attempts INTEGER DEFAULT 0,
              correct INTEGER DEFAULT 0,
              last_ts TEXT DEFAULT '',
              PRIMARY KEY(word_id, dim)
            );
            CREATE TABLE IF NOT EXISTS delayed_tests(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              word_id INTEGER NOT NULL,
              window_hours INTEGER NOT NULL,
              due_at TEXT NOT NULL,
              tested_at TEXT DEFAULT '',
              correct INTEGER DEFAULT -1,
              quality INTEGER DEFAULT 0,
              status TEXT DEFAULT 'pending',
              UNIQUE(word_id, window_hours)
            );
            CREATE INDEX IF NOT EXISTS idx_delayed_due ON delayed_tests(status, due_at);
        """)
''' + anchor
assert anchor in s
s = s.replace(anchor, add, 1)

anchor2 = "    def audit_candidates(self, deck_id: int, sample: int = 5) -> dict:"
add2 = '''    # ================= V3 能力模型 =================

    def record_ability(self, word_id, dim: str, correct: bool, quality: int = 0,
                       mode: str = "", source: str = "", meta: str = "",
                       ts: str = "") -> None:
        """记录一次能力事件（四维分账），并更新聚合表。"""
        import datetime as _dt
        ts = ts or _dt.datetime.now().isoformat(timespec="seconds")
        self._execute(
            "INSERT INTO ability_events(word_id, dim, mode, correct, quality, ts, source, meta)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (word_id, dim, mode, 1 if correct else 0, int(quality or 0), ts, source, meta),
            commit=False)
        self._execute(
            "INSERT INTO word_ability(word_id, dim, attempts, correct, last_ts)"
            " VALUES(?,?,1,?,?) ON CONFLICT(word_id, dim) DO UPDATE SET"
            " attempts=word_ability.attempts+1,"
            " correct=word_ability.correct+excluded.correct,"
            " last_ts=excluded.last_ts",
            (word_id, dim, 1 if correct else 0, ts))

    def ability_summary(self) -> dict:
        dims = {}
        for dim, att, ok, words in self._query(
                "SELECT dim, COALESCE(SUM(attempts),0), COALESCE(SUM(correct),0), COUNT(*) "
                "FROM word_ability GROUP BY dim"):
            dims[dim] = {"attempts": int(att), "correct": int(ok),
                         "accuracy": round(ok / att, 4) if att else None,
                         "words": int(words)}
        return dims

    def ability_weak(self, dim: str, limit: int = 20) -> list[dict]:
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, a.attempts, a.correct, a.last_ts"
            " FROM word_ability a JOIN words w ON w.id=a.word_id"
            " WHERE a.dim=? AND a.attempts>0"
            " ORDER BY (1.0*a.correct/a.attempts) ASC, a.attempts DESC, w.id ASC LIMIT ?",
            (dim, int(limit)))
        return [{"word_id": r[0], "word": r[1], "phonetic": r[2], "meaning": r[3],
                 "attempts": r[4], "correct": r[5],
                 "accuracy": round(r[5] / r[4], 4) if r[4] else None,
                 "last_ts": r[6]} for r in rows]

    def schedule_delayed(self, word_id: int, base_ts: str = "") -> None:
        """首次学会时为 24H / 7D / 30D 各建一条延迟验证（幂等）。"""
        import datetime as _dt
        try:
            base = _dt.datetime.fromisoformat(base_ts) if base_ts else _dt.datetime.now()
        except ValueError:
            base = _dt.datetime.now()
        for hours in (24, 24 * 7, 24 * 30):
            due = (base + _dt.timedelta(hours=hours)).isoformat(timespec="seconds")
            self._execute(
                "INSERT OR IGNORE INTO delayed_tests(word_id, window_hours, due_at)"
                " VALUES(?,?,?)", (word_id, hours, due))

    def delayed_pending(self, limit: int = 20, now: str = "") -> list[dict]:
        import datetime as _dt
        now = now or _dt.datetime.now().isoformat(timespec="seconds")
        rows = self._query(
            "SELECT d.id, d.word_id, d.window_hours, d.due_at, w.word, w.phonetic, w.meaning"
            " FROM delayed_tests d JOIN words w ON w.id=d.word_id"
            " WHERE d.status='pending' AND d.due_at <= ?"
            " ORDER BY d.due_at ASC LIMIT ?", (now, int(limit)))
        return [{"id": r[0], "word_id": r[1], "window_hours": r[2], "due_at": r[3],
                 "word": r[4], "phonetic": r[5], "meaning": r[6]} for r in rows]

    def delayed_answer(self, test_id: int, correct: bool, quality: int = 0) -> dict:
        import datetime as _dt
        rows = self._query(
            "SELECT word_id, window_hours, status FROM delayed_tests WHERE id=?", (test_id,))
        if not rows:
            raise ValueError("延迟测试不存在")
        if rows[0][2] != "pending":
            raise ValueError("该测试已完成")
        ts = _dt.datetime.now().isoformat(timespec="seconds")
        self._execute(
            "UPDATE delayed_tests SET tested_at=?, correct=?, quality=?, status='tested'"
            " WHERE id=?", (ts, 1 if correct else 0, int(quality or 0), test_id))
        return {"word_id": rows[0][0], "window_hours": rows[0][1], "correct": bool(correct)}

    def delayed_summary(self) -> dict:
        out = {}
        for hours, tested, ok, pending in self._query(
                "SELECT window_hours,"
                " SUM(CASE WHEN status='tested' THEN 1 ELSE 0 END),"
                " SUM(CASE WHEN status='tested' AND correct=1 THEN 1 ELSE 0 END),"
                " SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END)"
                " FROM delayed_tests GROUP BY window_hours"):
            out[str(hours)] = {"tested": int(tested or 0), "correct": int(ok or 0),
                               "rate": round(ok / tested, 4) if tested else None,
                               "pending": int(pending or 0),
                               "insufficient": int(tested or 0) < 30}
        return out

''' + anchor2
assert anchor2 in s
s = s.replace(anchor2, add2, 1)
p.write_text(s, encoding='utf-8')
print("db ability ok")
