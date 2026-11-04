# -*- coding: utf-8 -*-
"""SQLite 存储层：三档词库 + 复习状态 + 学习会话 + 每日统计。
单连接 + threading.Lock（FastAPI 线程池安全），写失败静默降级。
"""
import json
import sqlite3
import threading
from datetime import date, datetime
from typing import Optional

from .vocab import LEVEL_META, load_level, VISIBLE_DECKS
from .core.sm2 import DEFAULT_EASE

# 背单词屏蔽：长度≤3（"三位数"）+ 过于基础的功能词（代词/be/助动词/情态/介词/疑问词/数字序数）。
# 这类词学渣也绝不可能不会，出现在卡片里只会浪费时间。
BLOCKED_WORDS = frozenset("""
this that these those they them their there here where what when which who why how
being been have has had does could would should might must shall
about after before between because through under upon into with without from
first second third four five seven eight nine
""".split())

_SCHEMA = """
CREATE TABLE IF NOT EXISTS decks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  key TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  level INTEGER NOT NULL DEFAULT 0,
  description TEXT DEFAULT '',
  total_words INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS words (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  deck_id INTEGER NOT NULL,
  word TEXT NOT NULL,
  phonetic TEXT DEFAULT '',
  meaning TEXT NOT NULL,
  example TEXT DEFAULT '',
  example_cn TEXT DEFAULT '',
  example_video TEXT DEFAULT '',
  mnemonic TEXT DEFAULT '',
  exam_freq INTEGER DEFAULT 0,
  in_zsb_syllabus INTEGER DEFAULT 0,
  UNIQUE(deck_id, word)
);
CREATE INDEX IF NOT EXISTS idx_words_deck ON words(deck_id);
CREATE TABLE IF NOT EXISTS vocab_notes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  word TEXT UNIQUE NOT NULL,
  phonetic TEXT DEFAULT '',
  meaning TEXT DEFAULT '',
  example TEXT DEFAULT '',
  context_sentence TEXT DEFAULT '',
  source_desc TEXT DEFAULT '',
  created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS review_state (
  word_id INTEGER PRIMARY KEY,
  n INTEGER DEFAULT 0,
  interval_days INTEGER DEFAULT 0,
  ease REAL DEFAULT 2.5,
  due_date TEXT DEFAULT '',
  consecutive_correct INTEGER DEFAULT 0,
  consecutive_wrong INTEGER DEFAULT 0,
  mastered INTEGER DEFAULT 0,
  stability REAL DEFAULT 0,
  difficulty REAL DEFAULT 0,
  fsrs_state INTEGER DEFAULT 1,
  fsrs_step INTEGER DEFAULT 0,
  last_review TEXT DEFAULT '',
  reps INTEGER DEFAULT 0,
  lapses INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS study_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  deck_id INTEGER,
  session_type TEXT DEFAULT 'normal',
  started_at TEXT,
  ended_at TEXT,
  new_count INTEGER DEFAULT 0,
  review_count INTEGER DEFAULT 0,
  correct INTEGER DEFAULT 0,
  wrong INTEGER DEFAULT 0,
  streak_best INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS session_answers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  word_id INTEGER NOT NULL,
  quality INTEGER NOT NULL,
  response_time_ms INTEGER DEFAULT 0,
  is_new INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS tutorial_ex_done (
  tutorial_id INTEGER PRIMARY KEY,
  score INTEGER DEFAULT 0,
  total INTEGER DEFAULT 0,
  best_streak INTEGER DEFAULT 0,
  done_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tutorial_follow_done (
  tutorial_id INTEGER PRIMARY KEY,
  total INTEGER DEFAULT 0,
  done_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tutorial_follow_records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tutorial_id INTEGER NOT NULL,
  card_idx INTEGER NOT NULL,
  picked TEXT DEFAULT '',
  correct INTEGER DEFAULT 0,
  answer TEXT DEFAULT '',
  explanation TEXT DEFAULT '',
  UNIQUE(tutorial_id, card_idx)
);
CREATE TABLE IF NOT EXISTS tutorial_ex_records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tutorial_id INTEGER NOT NULL,
  q_idx INTEGER NOT NULL,
  picked TEXT DEFAULT '',
  correct INTEGER DEFAULT 0,
  answer TEXT DEFAULT '',
  explanation TEXT DEFAULT '',
  UNIQUE(tutorial_id, q_idx)
);
CREATE TABLE IF NOT EXISTS daily_stats (
  date TEXT PRIMARY KEY,
  new_count INTEGER DEFAULT 0,
  review_count INTEGER DEFAULT 0,
  correct INTEGER DEFAULT 0,
  wrong INTEGER DEFAULT 0,
  study_seconds INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS synonym_done (
  date TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS translate_done (
  sid INTEGER PRIMARY KEY,
  mode TEXT,
  verdict TEXT,
  answer TEXT,
  ts TEXT,
  cause TEXT,
  due_date TEXT,
  step INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS translate_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sid INTEGER,
  mode TEXT,
  answer TEXT,
  verdict TEXT,
  cause TEXT,
  ts TEXT,
  analysis TEXT DEFAULT '',
  tense TEXT DEFAULT '',
  pattern TEXT DEFAULT '',
  comment TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS phrase_review (
  phrase TEXT PRIMARY KEY,
  due_date TEXT,
  interval_days INTEGER DEFAULT 1,
  reps INTEGER DEFAULT 0,
  last_review TEXT,
  correct INTEGER DEFAULT 0,
  wrong INTEGER DEFAULT 0,
  stability REAL,
  difficulty REAL,
  fsrs_state INTEGER DEFAULT 1,
  fsrs_step INTEGER DEFAULT 0,
  lapses INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS phrase_done (
  date TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS session_cards (
  session_id INTEGER NOT NULL,
  word_id INTEGER NOT NULL,
  is_new INTEGER DEFAULT 0,
  position INTEGER DEFAULT 0,
  PRIMARY KEY(session_id, word_id)
);
CREATE TABLE IF NOT EXISTS session_retry (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  word_id INTEGER NOT NULL,
  is_new INTEGER DEFAULT 0,
  position INTEGER DEFAULT 0,
  consumed INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS exam_dates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  exam_date TEXT NOT NULL,
  exam_type TEXT DEFAULT 'other',
  created_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE TABLE IF NOT EXISTS wrong_questions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_type TEXT DEFAULT 'auto',
  source_desc TEXT DEFAULT '',
  question TEXT NOT NULL,
  options TEXT DEFAULT '',
  correct_answer TEXT DEFAULT '',
  user_answer TEXT DEFAULT '',
  explanation TEXT DEFAULT '',
  image_path TEXT DEFAULT '',
  category TEXT DEFAULT '',
  context TEXT DEFAULT '',
  wrong_count INTEGER DEFAULT 1,
  correct_count INTEGER DEFAULT 0,
  mastered INTEGER DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now','localtime')),
  last_wrong_at TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_wrongs_mastered ON wrong_questions(mastered);

CREATE TABLE IF NOT EXISTS grammar_seen (
  question_no INTEGER PRIMARY KEY,
  seen INTEGER NOT NULL DEFAULT 0,
  correct INTEGER NOT NULL DEFAULT 0,
  last_seen TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS practice_sessions (
  session_id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  state TEXT NOT NULL,
  updated_at TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS practice_stats (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  qtype TEXT NOT NULL,          -- reading / banked / cloze / saq / translation / writing
  correct INTEGER DEFAULT 0,
  wrong INTEGER DEFAULT 0,
  selfcheck INTEGER DEFAULT 0,  -- 翻译/写作/问答：自评完成次数
  date TEXT DEFAULT (date('now','localtime'))
);
CREATE TABLE IF NOT EXISTS speak_stats (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT DEFAULT (date('now','localtime')),
  attempts INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS custom_questions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  question TEXT NOT NULL,
  options TEXT DEFAULT '',
  correct_answer TEXT DEFAULT '',
  explanation TEXT DEFAULT '',
  category TEXT DEFAULT '',
  image_path TEXT DEFAULT '',
  source TEXT DEFAULT '',
  context TEXT DEFAULT '',
  qtype TEXT DEFAULT '',
  difficulty INTEGER DEFAULT 2,
  created_at TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS rhythm_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  date TEXT NOT NULL,
  kind TEXT NOT NULL,
  done INTEGER DEFAULT 0,
  word_count INTEGER DEFAULT 0,
  UNIQUE(date, kind)
);
-- 统计表当日累计 UPSERT 的冲突目标（无唯一约束时 ON CONFLICT(qtype,date) 无法工作）
CREATE UNIQUE INDEX IF NOT EXISTS idx_practice_stats_qd ON practice_stats(qtype, date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_speak_stats_date ON speak_stats(date);
"""


class VocabDB:
    def __init__(self, db_path: str):
        self._conn = sqlite3.connect(db_path, check_same_thread=False, timeout=10)
        self._lock = threading.RLock()
        self._lib_words: set | None = None  # 词库全部小写词集合（变形还原用）
        # WAL: 读写并发不互斥；synchronous=NORMAL: 写性能提升且崩溃安全
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.executescript(_SCHEMA)
        # 迁移：老库 words 表无 example_video 列 → ALTER 补列
        cols = {r[1] for r in self._conn.execute("PRAGMA table_info(words)").fetchall()}
        if "example_video" not in cols:
            self._conn.execute("ALTER TABLE words ADD COLUMN example_video TEXT DEFAULT ''")
        if "mnemonic" not in cols:
            self._conn.execute("ALTER TABLE words ADD COLUMN mnemonic TEXT DEFAULT ''")
        # 迁移：老库 review_state 无 FSRS 列 → ALTER 补列
        _rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(review_state)").fetchall()}
        for _col, _ddl in (
            ("stability", "REAL DEFAULT 0"),
            ("difficulty", "REAL DEFAULT 0"),
            ("fsrs_state", "INTEGER DEFAULT 1"),
            ("fsrs_step", "INTEGER DEFAULT 0"),
            ("last_review", "TEXT DEFAULT ''"),
            ("reps", "INTEGER DEFAULT 0"),
            ("lapses", "INTEGER DEFAULT 0"),
        ):
            if _col not in _rcols:
                self._conn.execute(f"ALTER TABLE review_state ADD COLUMN {_col} {_ddl}")
        if "exam_freq" not in cols:
            self._conn.execute("ALTER TABLE words ADD COLUMN exam_freq INTEGER DEFAULT 0")
        if "in_zsb_syllabus" not in cols:
            self._conn.execute("ALTER TABLE words ADD COLUMN in_zsb_syllabus INTEGER DEFAULT 0")
        # wrong_questions 迁移：老库无 context 列（大题干/原文材料）
        wcols = {r[1] for r in self._conn.execute("PRAGMA table_info(wrong_questions)").fetchall()}
        if "context" not in wcols:
            self._conn.execute("ALTER TABLE wrong_questions ADD COLUMN context TEXT DEFAULT ''")
        # P1-5 错因归因列（词不认识/语法不会/逻辑没懂/粗心, 由用户标记或 AI 初判）
        if "reason" not in wcols:
            self._conn.execute("ALTER TABLE wrong_questions ADD COLUMN reason TEXT DEFAULT ''")
        # translate_log 迁移：老库无解析列（analysis=JSON 数组, tense/pattern/comment=文本）
        lcols = {r[1] for r in self._conn.execute("PRAGMA table_info(translate_log)").fetchall()}
        for _lc in ("analysis", "tense", "pattern", "comment"):
            if _lc not in lcols:
                self._conn.execute(f"ALTER TABLE translate_log ADD COLUMN {_lc} TEXT DEFAULT ''")
        # custom_questions 迁移：老库无 source 列（文档=一套的套名）
        ccols = {r[1] for r in self._conn.execute("PRAGMA table_info(custom_questions)").fetchall()}
        if "source" not in ccols:
            self._conn.execute("ALTER TABLE custom_questions ADD COLUMN source TEXT DEFAULT ''")
        if "context" not in ccols:
            self._conn.execute("ALTER TABLE custom_questions ADD COLUMN context TEXT DEFAULT ''")
        if "qtype" not in ccols:
            self._conn.execute("ALTER TABLE custom_questions ADD COLUMN qtype TEXT DEFAULT ''")
        if "difficulty" not in ccols:
            self._conn.execute("ALTER TABLE custom_questions ADD COLUMN difficulty INTEGER DEFAULT 2")
        # review_state 迁移：老库无 collected 列 → 补列；仅首次迁移时把「收藏但未学过」的词回填为已收藏
        rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(review_state)").fetchall()}
        if "collected" not in rcols:
            self._conn.execute("ALTER TABLE review_state ADD COLUMN collected INTEGER DEFAULT 0")
            self._conn.execute("UPDATE review_state SET collected=1 WHERE n=0 AND interval_days=0")
        # phrase_review 迁移: 老库无 FSRS 列 → 补列(固定搭配升级 FSRS)
        _pcols = {r[1] for r in self._conn.execute("PRAGMA table_info(phrase_review)").fetchall()}
        for _col, _ddl in (
            ("stability", "REAL"),
            ("difficulty", "REAL"),
            ("fsrs_state", "INTEGER DEFAULT 1"),
            ("fsrs_step", "INTEGER DEFAULT 0"),
            ("lapses", "INTEGER DEFAULT 0"),
        ):
            if _col not in _pcols:
                self._conn.execute(f"ALTER TABLE phrase_review ADD COLUMN {_col} {_ddl}")
        # translate_done 迁移: 老库无错因/排期列 → 补列(句子翻译错句重练)
        _tcols = {r[1] for r in self._conn.execute("PRAGMA table_info(translate_done)").fetchall()}
        for _tcol, _tddl in (("cause", "TEXT DEFAULT ''"), ("due_date", "TEXT"), ("step", "INTEGER DEFAULT 0")):
            if _tcol not in _tcols:
                self._conn.execute(f"ALTER TABLE translate_done ADD COLUMN {_tcol} {_tddl}")
        self._conn.commit()

    def close(self):
        with self._lock:
            try:
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except sqlite3.Error:  # 资源清理尽力而为
                pass
            try:
                self._conn.close()
            except sqlite3.Error:  # 资源清理尽力而为
                pass

    def _query(self, sql: str, params: tuple = ()) -> list[tuple]:
        """锁内 execute + fetchall（读路径，不产生 commit 开销）。"""
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """锁内 execute，不 commit（供显式事务批处理，见 transaction()）。"""
        with self._lock:
            return self._conn.execute(sql, params)

    def _commit(self):
        with self._lock:
            self._conn.commit()

    def _exec(self, sql: str, params: tuple = ()) -> Optional[sqlite3.Cursor]:
        """execute + commit（单条写路径，保持向后兼容）。"""
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur

    # ---------- 词库导入 ----------

    def import_all_levels(self):
        """幂等导入三档词库（重复调用不产生重复行）。

        词库数据源升级（词数变化）时自动重建：清空业务数据全量重导，
        避免旧库静默跳过新词（word_id 变化会使旧进度失效，重建是唯一正确路径）。
        """
        # 词库版本校验：任一词库词数与数据源不符 -> 全量重建
        needs_rebuild = False
        with self._lock:
            rows = self._conn.execute("SELECT key, total_words FROM decks").fetchall()
        for key, stored_total in rows:
            try:
                actual = len(load_level(key))
            except KeyError:
                continue
            if stored_total != actual:
                needs_rebuild = True
                break
        if needs_rebuild:
            self._reset_all()

        for key, meta in LEVEL_META.items():
            items = load_level(key)
            with self._lock:
                cur = self._conn.execute("SELECT id FROM decks WHERE key=?", (key,))
                row = cur.fetchone()
            if row is None:
                with self._lock:
                    cur = self._conn.execute(
                        "INSERT INTO decks(key, name, level, description) VALUES(?,?,?,?)",
                        (key, meta["name"], meta["level"], meta["description"]),
                    )
                    deck_id = cur.lastrowid
            else:
                deck_id = row[0]
            with self._lock:
                cur = self._conn.execute(
                    "SELECT COUNT(*) FROM words WHERE deck_id=?", (deck_id,))
                existing = cur.fetchone()[0]
            if existing > 0:
                continue
            with self._lock:
                self._conn.executemany(
                    "INSERT OR IGNORE INTO words(deck_id, word, phonetic, meaning, example, example_cn, example_video, mnemonic)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    [(deck_id, i["word"], i["phonetic"], i["meaning"],
                      i["example"], i["example_cn"],
                      json.dumps(i["example_video"], ensure_ascii=False) if i.get("example_video") else "",
                      i.get("mnemonic", ""))
                     for i in items],
                )
                self._conn.execute(
                    "UPDATE decks SET total_words=? WHERE id=?", (len(items), deck_id))
                self._conn.commit()
        # 标记专升本考纲词(2026-09 用户拍板: 四级学习池只背专升本考纲词)
        self._mark_zsb_syllabus()

    def _mark_zsb_syllabus(self):
        """标记 words.in_zsb_syllabus(词是否在专升本考纲)。读 app/data/zsb_syllabus.json。"""
        import json as _json
        from pathlib import Path as _Path
        try:
            p = _Path(__file__).resolve().parent / "data" / "zsb_syllabus.json"
            words = _json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return
        with self._lock:
            self._conn.execute("UPDATE words SET in_zsb_syllabus=0")
            for i in range(0, len(words), 900):
                batch = words[i:i + 900]
                q = ",".join("?" * len(batch))
                self._conn.execute(
                    f"UPDATE words SET in_zsb_syllabus=1 WHERE lower(word) IN ({q})", batch)
            self._conn.commit()

    def _reset_all(self):
        """清空全部业务数据与词表（词库升级时调用）。"""
        with self._lock:
            for table in ("session_answers", "session_cards", "study_sessions",
                          "review_state", "words"):
                self._conn.execute(f"DELETE FROM {table}")
            self._conn.execute("UPDATE decks SET total_words=0")
            self._conn.commit()

    # ---------- 查询 ----------

    def _blocked_cond(self, alias: str = "w") -> str:
        """背单词屏蔽条件：三个字母及以下 + 过于基础的功能词。"""
        items = ",".join("'%s'" % w for w in BLOCKED_WORDS)
        return " AND LENGTH(%s.word) >= 4 AND LOWER(%s.word) NOT IN (%s)" % (alias, alias, items)

    def _core_only_cond(self, alias: str = "w") -> str:
        """学习/复习池分层条件(2026-09 修正): 只背核心层。

        规则(用户拍板: 背单词只背核心词, 词库浏览全量可查):
          zhuanshengben(主词库) → 只出 core(在四级词表 且 不在中考词表, ~1499 词)
          cet4 → 只出 core(3052; 滤掉与中考重叠的 basic 初中词)
          zhongkao → 放行(不拼此条件; 中考词全 basic, 闯关线第一阶段要整本背)
        词库浏览(query_words)不走此条件 = 全量显示。
        """
        return (" AND LOWER(%s.word) NOT IN (SELECT LOWER(word) FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='zhongkao'))"
                " AND LOWER(%s.word) IN (SELECT LOWER(word) FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='cet4'))"
                % (alias, alias))

    def _is_zhongkao(self, deck_id: int) -> bool:
        try:
            return bool(self._query("SELECT 1 FROM decks WHERE id=? AND key='zhongkao'", (deck_id,)))
        except Exception:
            return False

    def _is_cet4(self, deck_id: int) -> bool:
        try:
            return bool(self._query("SELECT 1 FROM decks WHERE id=? AND key='cet4'", (deck_id,)))
        except Exception:
            return False

    def _zsb_syllabus_cond(self, alias: str = "w") -> str:
        """四级学习池条件(2026-09 用户拍板): 只显示专升本词库漏录的考纲词。

        即「考纲内有(in_zsb_syllabus=1) 且 专升本词库没收」的词(~1024 个)——四级词本专用于补齐
        专升本词库漏录的考纲词。考纲词标记由 app/data/zsb_syllabus.json 导入。
        """
        return (" AND %s.in_zsb_syllabus=1"
                " AND LOWER(%s.word) NOT IN (SELECT LOWER(word) FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='zhuanshengben'))"
                % (alias, alias))

    def _learn_cond(self, deck_id: int, alias: str = "w") -> str:
        """学习/复习池分层条件: 中考=空(全 basic); 专升本=core; 四级=专升本考纲词。"""
        if self._is_zhongkao(deck_id):
            return ""
        if self._is_cet4(deck_id):
            return self._zsb_syllabus_cond(alias)
        return self._core_only_cond(alias)

    def _cross_deck_learned_cond(self, deck_id: int, alias: str = "w") -> str:
        """跨词库去重：排除「同一单词已在别的词库学过」的词。

        review_state 按 word_id 存，而同一个单词在中考/专升本/四级里是三条
        不同的 words 行 —— 导致中考学过 able 后，专升本还把 able 当新词。
        词库间重复词多达 3795 个，必须按 word 文本去重。
        """
        return (" AND LOWER(%s.word) NOT IN ("
                "SELECT LOWER(w2.word) FROM words w2"
                " JOIN review_state r2 ON r2.word_id = w2.id"
                " WHERE w2.deck_id <> %d)" % (alias, int(deck_id)))

    def _cross_deck_review_cond(self, deck_id: int, alias: str = "w") -> str:
        """跨词库复习去重：同一单词若在多个词库都有复习记录，
        只让 deck_id 最小的那个库负责复习，避免同一个词被复习两遍。

        用 `NOT IN` 而非 `NOT EXISTS`：后者是相关子查询，外层每行都要
        重跑一次内层（实测 1.6 秒/次），前者子查询只执行一次（毫秒级）。
        """
        return (" AND LOWER(%s.word) NOT IN ("
                "SELECT LOWER(w2.word) FROM words w2"
                " JOIN review_state r2 ON r2.word_id = w2.id"
                " WHERE w2.deck_id < %d)" % (alias, int(deck_id)))

    def _deck_id(self, deck_key: str) -> Optional[int]:
        if deck_key == "collected":
            return 0
        rows = self._query("SELECT id FROM decks WHERE key=?", (deck_key,))
        return rows[0][0] if rows else None

    def _deck_key(self, deck_id: int) -> Optional[str]:
        if deck_id == 0:
            return "collected"
        rows = self._query("SELECT key FROM decks WHERE id=?", (deck_id,))
        return rows[0][0] if rows else None

    def list_decks(self) -> list[dict]:
        rows = self._query("SELECT key, name, level, description, total_words FROM decks ORDER BY level")
        return [{"key": r[0], "name": r[1], "level": r[2],
                 "description": r[3], "total_words": r[4]} for r in rows]

    def word_count(self, deck_key: str) -> int:
        deck_id = self._deck_id(deck_key)
        if deck_id is None:
            return 0
        rows = self._query("SELECT COUNT(*) FROM words WHERE deck_id=?", (deck_id,))
        return rows[0][0]

    def pool_count(self, deck_id: int) -> int:
        """背单词池大小（学习侧实际可取的词数）：与 due/new 取词同样过滤。

        浏览/搜索是全量，学习池按核心层收敛（2026-09 用户拍板: 背单词只背核心词）。
        """
        rows = self._query(
            "SELECT COUNT(*) FROM words w WHERE w.deck_id=?"
            + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id,))
        return rows[0][0]

    def pool_learned_count(self, deck_id: int) -> int:
        """背单词池内「已学」词数（与 pool_count 同过滤 + 有复习记录）。

        进度 = pool_learned_count / pool_count —— 学习侧唯一正确口径。
        """
        rows = self._query(
            "SELECT COUNT(*) FROM words w JOIN review_state r ON r.word_id=w.id"
            " WHERE w.deck_id=?" + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id,))
        return rows[0][0]

    def _word_dict(self, r) -> dict:
        """words 表行 → dict（含 example_video 解析）。"""
        d = dict(zip(("id", "word", "phonetic", "meaning", "example", "example_cn",
                      "example_video", "mnemonic"), r[:8]))
        if d.get("example_video"):
            try:
                d["example_video"] = json.loads(d["example_video"])
            except (ValueError, TypeError):
                d["example_video"] = None
        else:
            d["example_video"] = None
        return d

    def query_words(self, deck_key: str, limit: int = 20, offset: int = 0) -> list[dict]:
        deck_id = self._deck_id(deck_key)
        if deck_id is None:
            return []
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn, example_video, mnemonic FROM words"
            " WHERE deck_id=? ORDER BY word LIMIT ? OFFSET ?",
            (deck_id, limit, offset),
        )
        return [self._word_dict(r) for r in rows]

    def search_words(self, deck_key: str, q: str) -> list[dict]:
        """全词库自由搜索(2026-09): 跨所有 deck、不受分层/core 过滤限制。
        词首/词中/中文释义/音标子串匹配, 大小写不敏感; 词首前缀匹配优先排序。"""
        like = f"%{q}%"
        prefix = f"{q}%"
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn, example_video, mnemonic FROM words"
            " WHERE word LIKE ? OR meaning LIKE ? OR phonetic LIKE ?"
            " ORDER BY (word LIKE ?) DESC, word LIMIT 60",
            (like, like, like, prefix),
        )
        seen, out = set(), []
        for r in rows:
            w = self._word_dict(r)
            k = w["word"].lower()
            if k in seen:
                continue
            seen.add(k)
            out.append(w)
        return out

    # ---------- 题目生词：查词 / 收藏 / 生词本 / 考频 ----------

    def _library_word_set(self) -> set:
        """词库全部小写词集合（实例级缓存）。"""
        if self._lib_words is None:
            self._lib_words = {r[0] for r in self._query("SELECT LOWER(word) FROM words")}
        return self._lib_words

    def word_lookup(self, word: str) -> dict | None:
        """查词：先精确匹配，失败则词形还原（playing→play, studied→study）再匹配；
        词库外查生词本。返回含 lemma/original 标注。"""
        w = (word or "").strip().lower()
        if not w:
            return None

        def _hit(cand: str):
            rows = self._query(
                "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
                " w.exam_freq FROM words w WHERE LOWER(w.word)=?"
                " ORDER BY w.exam_freq DESC, w.deck_id LIMIT 1", (cand,))
            if rows:
                r = rows[0]
                return {"word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
                        "example": r[4] or "", "example_cn": r[5] or "",
                        "exam_freq": r[6] or 0, "in_library": True, "word_id": r[0]}
            return None

        info = _hit(w)
        if info is None:
            # 词形还原：先精确检索词库集合，再取字母命中的候选查库
            from .core.word_tools import lemmatize_candidates
            lib = self._library_word_set()
            for cand in lemmatize_candidates(w, lib):
                hit = _hit(cand)
                if hit:
                    hit["original"] = word
                    hit["lemma"] = cand
                    info = hit
                    break
        if info is None:
            rows = self._query(
                "SELECT word, phonetic, meaning, example, context_sentence, source_desc"
                " FROM vocab_notes WHERE LOWER(word)=?", (w,))
            if rows:
                r = rows[0]
                info = {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                        "example": r[3] or "", "context_sentence": r[4] or "",
                        "source_desc": r[5] or "", "exam_freq": 0,
                        "in_library": False, "word_id": None}
        return info
        rows = self._query(
            "SELECT word, phonetic, meaning, example, context_sentence, source_desc"
            " FROM vocab_notes WHERE LOWER(word)=?", (w,))
        if rows:
            r = rows[0]
            return {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                    "example": r[3] or "", "context_sentence": r[4] or "",
                    "source_desc": r[5] or "", "exam_freq": 0,
                    "in_library": False, "word_id": None}
        return None

    def collect_word(self, word: str, sentence: str = "", source: str = "") -> dict:
        """收藏生词：词库内→立即进复习队列；词库外→进生词本。"""
        w = (word or "").strip()
        if not w:
            raise ValueError("单词为空")
        lookup = self.word_lookup(w)
        today = date.today().isoformat()
        if lookup and lookup.get("in_library"):
            wid = lookup["word_id"]
            rs = self.get_review_state(wid)
            if rs is None:
                self.upsert_review_state(wid, 0, 0, DEFAULT_EASE, today, 0, 0, 0)
                self.mark_collected(wid, source)
                return {"word": lookup["word"], "in_library": True, "collected": True,
                        "status": "已加入生词本，明天起安排复习"}
            if rs.get("collected"):
                return {"word": lookup["word"], "in_library": True, "collected": False,
                        "status": "已在生词本/复习中"}
            self.mark_collected(wid, source)
            return {"word": lookup["word"], "in_library": True, "collected": True,
                    "status": "已加入生词本（保留原复习进度）"}
        # 词库外 → vocab_notes upsert
        with self._lock:
            self._conn.execute(
                "INSERT INTO vocab_notes(word, phonetic, meaning, example, context_sentence, source_desc)"
                " VALUES(?,?,?,?,?,?)"
                " ON CONFLICT(word) DO UPDATE SET context_sentence=excluded.context_sentence,"
                " source_desc=excluded.source_desc",
                (w, (lookup or {}).get("phonetic", "") or "",
                 (lookup or {}).get("meaning", "") or "",
                 (lookup or {}).get("example", "") or "",
                 (sentence or "").strip(), (source or "").strip()))
            self._conn.commit()
        return {"word": w, "in_library": False, "collected": True,
                "status": "已加入生词本（超纲词，自动记录原句）"}

    def collect_word_by_id(self, word_id: int, source: str = "") -> dict:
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

    def mark_collected(self, word_id: int, source: str = "") -> None:
        """把词库内的词标记为「已收藏进生词本」（不动 SM-2 学习进度）。"""
        with self._lock:
            self._conn.execute("UPDATE review_state SET collected=1 WHERE word_id=?", (word_id,))
            self._conn.commit()

    def note_words(self, limit: int = 300) -> list[dict]:
        """生词本列表（词库外收藏）。"""
        rows = self._query(
            "SELECT word, phonetic, meaning, example, context_sentence, source_desc, created_at"
            " FROM vocab_notes ORDER BY id DESC LIMIT ?", (limit,))
        return [{"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                 "example": r[3] or "", "context_sentence": r[4] or "",
                 "source_desc": r[5] or "", "created_at": r[6] or ""} for r in rows]

    def collected_words(self, limit: int = 200, offset: int = 0, q: str = "") -> tuple[list, int]:
        """生词本合并列表：词库内收藏（复习队列）+ 词库外收藏（vocab_notes）。

        词库内的词带完整词条（音标/释义/例句/记忆法），标注 in_library=True；
        词库外的词保留原句与来源，标注 in_library=False。按字母排序、去重。
        """
        q = (q or "").strip()
        like = f"%{q}%" if q else "%"
        items: dict[str, dict] = {}
        # ① 词库内：已在复习队列的词
        rows = self._query(
            "SELECT w.word, w.phonetic, w.meaning, w.example, w.example_cn, w.mnemonic,"
            " w.exam_freq, r.mastered, r.due_date FROM review_state r"
            " JOIN words w ON w.id=r.word_id"
            " WHERE r.collected=1 AND LOWER(w.word) LIKE ?", (like,))
        for r in rows:
            items[r[0].lower()] = {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                                   "example": r[3] or "", "example_cn": r[4] or "",
                                   "mnemonic": r[5] or "", "exam_freq": r[6] or 0,
                                   "mastered": r[7] or 0, "due_date": r[8] or "",
                                   "in_library": True, "source": "复习队列"}
        # ② 词库外：vocab_notes
        rows = self._query(
            "SELECT word, phonetic, meaning, example, context_sentence, source_desc"
            " FROM vocab_notes WHERE LOWER(word) LIKE ?", (like,))
        for r in rows:
            key = r[0].lower()
            if key not in items:
                items[key] = {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                              "example": r[3] or "", "example_cn": "",
                              "context_sentence": r[4] or "", "source_desc": r[5] or "",
                              "in_library": False, "source": "生词本"}
        merged = sorted(items.values(), key=lambda x: x["word"].lower())
        return merged[offset:offset + limit], len(merged)

    def collected_spell_words(self) -> list[dict]:
        """生词本拼写训练取词池：词库内已收藏（完整词条 + word_id + 记忆状态）。

        含 review_state 的到期/掌握/遗忘数据与最近一次练习时间，
        由 StudyService 做智能选取与排序。
        """
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.mnemonic, w.exam_freq, r.mastered, r.due_date, r.lapses,"
            " r.consecutive_wrong, r.stability, r.reps, r.last_review"
            " FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE r.collected=1"
            + self._blocked_cond("w"))
        last = self._query(
            "SELECT a.word_id, MAX(ss.started_at) FROM session_answers a"
            " JOIN study_sessions ss ON ss.id=a.session_id GROUP BY a.word_id")
        last_map = {r[0]: r[1] or "" for r in last}
        out = []
        for r in rows:
            out.append({"id": r[0], "word": r[1], "phonetic": r[2] or "",
                        "meaning": r[3] or "", "example": r[4] or "",
                        "example_cn": r[5] or "", "mnemonic": r[6] or "",
                        "exam_freq": r[7] or 0, "mastered": r[8] or 0,
                        "due_date": r[9] or "", "lapses": r[10] or 0,
                        "consecutive_wrong": r[11] or 0, "stability": r[12] or 0,
                        "reps": r[13] or 0, "last_review": r[14] or "",
                        "last_practiced": last_map.get(r[0], "")})
        # 按单词去重：同一词跨词库存在时，保留考频最高、未掌握、遗忘信号更足的那份
        best: dict[str, dict] = {}
        for item in out:
            k = item["word"].lower()
            cur = best.get(k)
            if cur is None:
                best[k] = item
                continue
            def _score(x: dict) -> tuple:
                return (int(x.get("exam_freq") or 0),
                        -int(x.get("mastered") or 0),
                        int(x.get("lapses") or 0) + int(x.get("consecutive_wrong") or 0),
                        int(x.get("reps") or 0))
            if _score(item) > _score(cur):
                best[k] = item
        return list(best.values())

    def delete_collected(self, word: str) -> bool:
        """移出生词本：从复习队列（词库内）与 vocab_notes（词库外）同时移除。"""
        w = (word or "").strip().lower()
        if not w:
            return False
        with self._lock:
            c1 = self._conn.execute(
                "UPDATE review_state SET collected=0 WHERE word_id IN"
                " (SELECT id FROM words WHERE LOWER(word)=?)", (w,))
            c2 = self._conn.execute("DELETE FROM vocab_notes WHERE LOWER(word)=?", (w,))
            self._conn.commit()
            return (c1.rowcount or 0) + (c2.rowcount or 0) > 0

    def set_exam_freqs(self, freq_map: dict) -> None:
        """批量写入真题考频：freq_map: {word: count}，单事务 executemany 快速写入。"""
        if not freq_map:
            return
        pairs = [(int(f), w.lower()) for w, f in freq_map.items()
                 if w and str(w).isalpha()]
        if not pairs:
            return
        with self._lock:
            self._conn.executemany(
                "UPDATE words SET exam_freq=? WHERE LOWER(word)=?", pairs)
            self._conn.commit()

    def words_with_exam_freq(self, deck_id: int, limit: int = 50) -> list[dict]:
        """查询某词库里真题出现过的词（考频排序）。"""
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.exam_freq FROM words w"
            " WHERE w.deck_id=? AND w.exam_freq>0 ORDER BY w.exam_freq DESC LIMIT ?",
            (deck_id, limit))
        return [{"id": r[0], "word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
                 "exam_freq": r[4] or 0} for r in rows]

    def requeue_card(self, session_id: int, word_id: int) -> None:
        """连错重学：把答错的卡排到会话尾部（本轮再学一次，第二次错才真判遗忘）。"""
        with self._lock:
            pos = self._conn.execute(
                "SELECT COALESCE(MAX(position),0)+1 FROM session_retry WHERE session_id=?",
                (session_id,)).fetchone()[0]
            self._conn.execute(
                "INSERT INTO session_retry(session_id, word_id, is_new, position)"
                " SELECT ?, word_id, is_new, ? FROM session_cards"
                " WHERE session_id=? AND word_id=? LIMIT 1",
                (session_id, pos, session_id, word_id))
            self._conn.commit()

    def card_in_retry(self, session_id: int, word_id: int) -> bool:
        """该词是否在重学队列（未消费）。"""
        rows = self._query(
            "SELECT 1 FROM session_retry WHERE session_id=? AND word_id=? AND consumed=0",
            (session_id, word_id))
        return bool(rows)

    def consume_retry(self, session_id: int, word_id: int) -> None:
        """重学卡答完后标记已消费。"""
        with self._lock:
            self._conn.execute(
                "UPDATE session_retry SET consumed=1 WHERE session_id=? AND word_id=?",
                (session_id, word_id))
            self._conn.commit()

    def retry_remaining(self, session_id: int) -> int:
        """未消费的重学卡数。"""
        rows = self._query(
            "SELECT COUNT(*) FROM session_retry WHERE session_id=? AND consumed=0", (session_id,))
        return rows[0][0] if rows else 0

    def session_remaining_cards(self, session_id: int) -> list[dict]:
        """续学用：会话未答卡（含重学卡）。"""
        rows = self._query(
            "SELECT c.word_id, c.is_new, c.position, w.word, w.phonetic, w.meaning,"
            " w.example, w.example_cn, w.example_video FROM session_cards c"
            " JOIN words w ON w.id = c.word_id"
            " WHERE c.session_id=? AND c.word_id NOT IN"
            " (SELECT word_id FROM session_answers WHERE session_id=?)"
            " ORDER BY c.position", (session_id, session_id))
        rrows = self._query(
            "SELECT r.word_id, r.is_new, r.position, w.word, w.phonetic, w.meaning,"
            " w.example, w.example_cn, w.example_video FROM session_retry r"
            " JOIN words w ON w.id = r.word_id"
            " WHERE r.session_id=? AND r.consumed=0 ORDER BY r.position", (session_id,))
        out = []
        for r in rows:
            d = {"word_id": r[0], "is_new": r[1], "position": r[2]}
            w = self._word_dict((r[0],) + r[3:9])
            d.update({k: w[k] for k in ("word", "phonetic", "meaning", "example",
                                        "example_cn", "example_video")})
            out.append(d)
        for r in rrows:
            d = {"word_id": r[0], "is_new": r[1], "position": r[2]}
            w = self._word_dict((r[0],) + r[3:9])
            d.update({k: w[k] for k in ("word", "phonetic", "meaning", "example",
                                        "example_cn", "example_video")})
            out.append(d)
        out.sort(key=lambda x: x["position"])
        return out

    def unfinished_session(self, deck_id: int) -> Optional[int]:
        """最近一个「有答题记录」的未结束会话 id（中途退出续学用）。

        只按 id 取最近会踩坑：用户点开学习页会产生一个空会话（0 答案），
        它会把上一轮真正有进度的会话顶掉，「继续上次」就变成了空壳。
        因此要求至少答过 1 题。
        """
        rows = self._query(
            "SELECT s.id FROM study_sessions s"
            " WHERE s.deck_id=? AND (s.ended_at IS NULL OR s.ended_at='')"
            " AND EXISTS (SELECT 1 FROM session_answers a WHERE a.session_id=s.id)"
            " ORDER BY s.id DESC LIMIT 1", (deck_id,))
        return rows[0][0] if rows else None

    # ---------- 复习状态 ----------

    def get_review_state(self, word_id: int) -> Optional[dict]:
        rows = self._query(
            "SELECT word_id, n, interval_days, ease, due_date,"
            " consecutive_correct, consecutive_wrong, mastered, collected,"
            " stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses"
            " FROM review_state WHERE word_id=?",
            (word_id,),
        )
        if not rows:
            return None
        row = rows[0]
        keys = ("word_id", "n", "interval_days", "ease", "due_date",
                "consecutive_correct", "consecutive_wrong", "mastered", "collected",
                "stability", "difficulty", "fsrs_state", "fsrs_step", "last_review", "reps", "lapses")
        return dict(zip(keys, row))

    def upsert_review_state(self, word_id: int, n: int, interval_days: int, ease: float,
                            due_date: str, consec_correct: int, consec_wrong: int,
                            mastered: int = 0, commit: bool = True,
                            stability: float = 0, difficulty: float = 0,
                            fsrs_state: int = 1, fsrs_step: int = 0,
                            last_review: str = "", reps: int = 0, lapses: int = 0):
        self._execute(
            "INSERT INTO review_state(word_id, n, interval_days, ease, due_date,"
            " consecutive_correct, consecutive_wrong, mastered,"
            " stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(word_id) DO UPDATE SET n=excluded.n,"
            " interval_days=excluded.interval_days, ease=excluded.ease,"
            " due_date=excluded.due_date,"
            " consecutive_correct=excluded.consecutive_correct,"
            " consecutive_wrong=excluded.consecutive_wrong,"
            " mastered=excluded.mastered,"
            " stability=excluded.stability, difficulty=excluded.difficulty,"
            " fsrs_state=excluded.fsrs_state, fsrs_step=excluded.fsrs_step,"
            " last_review=excluded.last_review, reps=excluded.reps, lapses=excluded.lapses",
            (word_id, n, interval_days, ease, due_date, consec_correct, consec_wrong, mastered,
             stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses),
        )
        if commit:
            self._commit()

    def get_flow_state(self) -> tuple[int, int]:
        """返回 (max_consecutive_correct, max_consecutive_wrong) 全局峰值。"""
        rows = self._query(
            "SELECT COALESCE(MAX(consecutive_correct),0), COALESCE(MAX(consecutive_wrong),0)"
            " FROM review_state")
        row = rows[0]
        return (row[0] or 0, row[1] or 0)

    def last_session_flow(self) -> tuple[int, int]:
        """最近一次会话结尾的 (连续答对, 连续答错) —— 心流跨会话记忆。"""
        rows = self._query("SELECT id FROM study_sessions ORDER BY id DESC LIMIT 1")
        if not rows:
            return (0, 0)
        sid = rows[0][0]
        quals = [r[0] for r in self._query(
            "SELECT quality FROM session_answers WHERE session_id=? ORDER BY id DESC", (sid,))
        ]
        correct_streak = 0
        for q in quals:
            if q >= 3:
                correct_streak += 1
            else:
                break
        wrong_streak = 0
        for q in quals:
            if q < 3:
                wrong_streak += 1
            else:
                break
        return (correct_streak, wrong_streak)

    def all_words(self, deck_id: int) -> list[dict]:
        """某词库全部单词（闯关地图按难度分层取词用）。"""
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic FROM words w WHERE w.deck_id=?", (deck_id,))
        keys = ("id", "word", "phonetic", "meaning", "example", "example_cn", "example_video", "mnemonic")
        return [dict(zip(keys, r)) for r in rows]

    def due_words(self, deck_id: int, today: str, limit: int) -> list[dict]:
        """到期复习队列 —— 按 **遗忘风险 × 真题频率** 排序（最该复习的排最前）。

        优先级 = R / freq_factor，其中：
          R = 0.9 ^ (距上次复习天数 / stability)      # 越低越可能忘
          freq_factor = 1 + 0.5 * min(exam_freq, 20)/20   # 高频词因子更大 → 优先级更靠前

        为什么加频率：一个真题出现 270 次的词（people）和一个只出现 1 次的词，
        遗忘概率相同时，前者对分数的边际收益高得多。频率最多把优先级提升 50%，
        不会颠倒「快忘了 vs 很熟」的基本判断。
        已掌握（mastered=1）不再进队列。
        """
        import datetime as _dt
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
            " COALESCE(r.stability, 0), COALESCE(r.last_review, ''),"
            " COALESCE(w.exam_freq, 0)"
            " FROM words w"
            " JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.due_date <= ?"
            " AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
            " AND COALESCE(r.mastered, 0) = 0"
            + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_review_cond(deck_id, "w"),
            (deck_id, today),
        )
        try:
            today_d = _dt.date.fromisoformat(today)
        except Exception:
            today_d = _dt.date.today()
        out = []
        for r in rows:
            d = self._word_dict(r[:8])
            d["due_date"], d["interval_days"] = r[8], r[9]
            # 可提取性 R：越低越该复习
            stab = max(float(r[10] or 0), 1.0)
            lr = (r[11] or "")[:10]
            try:
                days = max(0.0, (today_d - _dt.date.fromisoformat(lr)).days)
            except Exception:
                days = max(0.0, float(d.get("interval_days") or 0))
            R = 0.9 ** (days / stab)
            freq = int(r[12] or 0)
            # 真题频率权重：对数刻度，freq=0 → 1.0，freq≈270 → 1.5
            # 用对数而非线性+封顶，保证 20 次和 200 次的词仍有区分度
            import math as _math
            freq_factor = 1.0 + 0.5 * (_math.log1p(freq) / _math.log1p(270.0))
            d["_prio"] = R / freq_factor
            d["exam_freq"] = freq
            out.append(d)
        # 优先级升序（越该复习越靠前）；同档用日期种子洗牌
        import random as _random
        rnd = _random.Random(today)
        for it in out:
            it["_jit"] = rnd.random() * 0.005
        out.sort(key=lambda x: (round(x["_prio"], 4), x["_jit"]))
        for it in out:
            it.pop("_prio", None)
            it.pop("_jit", None)
        return out[:limit]

    def learned_words(self, deck_id: int, limit: int, exclude_ids=None,
                      today: str = "", within_days=None) -> list[dict]:
        """已学过但（可能）未到期的词 —— 复习量不足时补足用。

        **这是「鬼打墙」的关键路径**：到期词不够时，学习计划会从这里补足。
        旧实现 `ORDER BY due_date ASC` 每天返回同一批词，用户连续几天看到
        完全相同的顺序。现在改为：
        - 候选池 = 最久未复习的前 3×limit 个（保证优先补该补的）
        - 池内按「日期种子」洗牌 → 同一天稳定、换一天顺序变化
        - 排除已掌握（mastered=1）
        - within_days：只补「未来 N 天内也会到期」的词（避免早早复习没到点的词）
        """
        sql = ("SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
               " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
               " COALESCE(w.exam_freq, 0), COALESCE(r.last_review, '') FROM words w"
               " JOIN review_state r ON r.word_id = w.id"
               " WHERE w.deck_id=? AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
               " AND COALESCE(r.mastered, 0) = 0"
               + self._blocked_cond("w")
               + self._learn_cond(deck_id, "w")
               + self._cross_deck_review_cond(deck_id, "w"))
        params = [deck_id]
        ex = [int(i) for i in (exclude_ids or [])]
        if ex:
            sql += " AND w.id NOT IN (%s)" % ",".join("?" * len(ex))
            params += ex
        if within_days:
            import datetime as _dt
            base = today or _dt.date.today().isoformat()
            try:
                until = (_dt.date.fromisoformat(base)
                         + _dt.timedelta(days=int(within_days))).isoformat()
            except Exception:
                until = base
            sql += " AND r.due_date <= ?"
            params.append(until)
        # 最久未复习优先；同一天复习过的词里真题频率高的优先
        sql += (" ORDER BY COALESCE(r.last_review, '') ASC,"
                " COALESCE(w.exam_freq, 0) DESC, w.id ASC LIMIT ?")
        params.append(max(int(limit) * 3, int(limit)))
        rows = self._query(sql, tuple(params))
        out = []
        for r in rows:
            d = self._word_dict(r[:8])
            d["due_date"], d["interval_days"] = r[8], r[9]
            d["exam_freq"] = int(r[10] or 0)
            d["_lr"] = r[11] or ""
            out.append(d)
        # 池内再排一次：最久未复习 → 真题频率高 → 日期种子微扰（同天稳定、隔日变化）
        import random as _random
        rnd = _random.Random(today or "")
        for it in out:
            it["_jit"] = rnd.random() * 0.001
        out.sort(key=lambda x: (x["_lr"], -x["exam_freq"], x["_jit"]))
        for it in out:
            it.pop("_lr", None)
            it.pop("_jit", None)
        return out[:limit]

    def due_count(self, deck_id: int, today: str) -> int:
        rows = self._query(
            "SELECT COUNT(*) FROM words w JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.due_date <= ?"
            " AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
            + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_review_cond(deck_id, "w"),
            (deck_id, today))
        return rows[0][0]

    def upcoming_due_count(self, deck_id: int, today: str, days: int = 7) -> int:
        """未来 N 天(不含今天)到期复习数 —— 首页「未来复习压力」。"""
        import datetime as _dt
        end = (_dt.date.fromisoformat(today) + _dt.timedelta(days=days)).isoformat()
        rows = self._query(
            "SELECT COUNT(*) FROM words w JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.due_date > ? AND r.due_date <= ?"
            " AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
            + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id, today, end))
        return rows[0][0]

    def new_words(self, deck_id: int, limit: int) -> list[dict]:
        """从未学过的词（无 review_state），随机抽取。"""
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic FROM words w"
            " LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w") + " ORDER BY RANDOM() LIMIT ?",
            (deck_id, limit),
        )
        return [self._word_dict(r) for r in rows]

    def new_word_pool(self, deck_id: int) -> list[dict]:
        """某词库全部未学词（标准学习按 基础→核心→提高 排序取词用）。"""
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, w.exam_freq FROM words w"
            " LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_learned_cond(deck_id, "w"),
            (deck_id,))
        out = []
        for r in rows:
            d = dict(zip(("id", "word", "phonetic", "meaning", "example", "example_cn",
                          "example_video", "mnemonic"), r[:8]))
            d["exam_freq"] = r[8] or 0
            out.append(d)
        return out

    def new_word_count(self, deck_id: int) -> int:
        rows = self._query(
            "SELECT COUNT(*) FROM words w LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_learned_cond(deck_id, "w"),
            (deck_id,))
        return rows[0][0]

    # ---------- 会话 ----------

    def create_session(self, deck_id: int, session_type: str,
                       new_count: int, review_count: int, started_at: str) -> int:
        cur = self._exec(
            "INSERT INTO study_sessions(deck_id, session_type, started_at,"
            " new_count, review_count) VALUES(?,?,?,?,?)",
            (deck_id, session_type, started_at, new_count, review_count),
        )
        return cur.lastrowid

    def get_session(self, session_id: int) -> Optional[dict]:
        rows = self._query(
            "SELECT id, deck_id, session_type, started_at, ended_at, new_count,"
            " review_count, correct, wrong, streak_best FROM study_sessions WHERE id=?",
            (session_id,),
        )
        if not rows:
            return None
        row = rows[0]
        keys = ("id", "deck_id", "session_type", "started_at", "ended_at", "new_count",
                "review_count", "correct", "wrong", "streak_best")
        return dict(zip(keys, row))

    def update_session_answered(self, session_id: int, correct: int, wrong: int,
                                streak_best: int, commit: bool = True):
        self._execute(
            "UPDATE study_sessions SET correct=?, wrong=?, streak_best=? WHERE id=?",
            (correct, wrong, streak_best, session_id),
        )
        if commit:
            self._commit()

    def end_session(self, session_id: int, ended_at: str):
        self._exec("UPDATE study_sessions SET ended_at=? WHERE id=?", (ended_at, session_id))

    def add_session_cards(self, session_id: int, cards: list[tuple[int, int, int]]):
        """cards: [(word_id, is_new, position), ...]"""
        with self._lock:
            self._conn.executemany(
                "INSERT INTO session_cards(session_id, word_id, is_new, position)"
                " VALUES(?,?,?,?)",
                [(session_id, w, n, p) for w, n, p in cards],
            )
            self._conn.commit()

    def list_session_cards(self, session_id: int) -> list[dict]:
        rows = self._query(
            "SELECT c.word_id, c.is_new, c.position, w.word, w.phonetic, w.meaning,"
            " w.example, w.example_cn FROM session_cards c"
            " JOIN words w ON w.id = c.word_id WHERE c.session_id=?"
            " ORDER BY c.position",
            (session_id,),
        )
        keys = ("word_id", "is_new", "position", "word", "phonetic", "meaning", "example", "example_cn")
        return [dict(zip(keys, row)) for row in rows]

    def answered_word_ids(self, session_id: int) -> set[int]:
        rows = self._query("SELECT word_id FROM session_answers WHERE session_id=?", (session_id,))
        return {r[0] for r in rows}

    def add_answer(self, session_id: int, word_id: int, quality: int,
                   response_time_ms: int, is_new: bool, commit: bool = True):
        self._execute(
            "INSERT INTO session_answers(session_id, word_id, quality, response_time_ms, is_new)"
            " VALUES(?,?,?,?,?)",
            (session_id, word_id, quality, response_time_ms, 1 if is_new else 0),
        )
        if commit:
            self._commit()

    def update_answer(self, session_id: int, word_id: int, quality: int,
                      response_time_ms: int, commit: bool = True):
        """重学卡重答：更新为最终结果（不新增记录，保证一个词只统计一次）。"""
        self._execute(
            "UPDATE session_answers SET quality=?, response_time_ms=?"
            " WHERE session_id=? AND word_id=?",
            (quality, response_time_ms, session_id, word_id))
        if commit:
            self._commit()

    def session_answer_stats(self, session_id: int) -> dict:
        rows = self._query(
            "SELECT COUNT(*),"
            " SUM(CASE WHEN quality>=3 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN quality<3 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN is_new=1 THEN 1 ELSE 0 END)"
            " FROM session_answers WHERE session_id=?",
            (session_id,),
        )
        row = rows[0]
        return {"total": row[0] or 0, "correct": row[1] or 0, "wrong": row[2] or 0,
                "new_answered": row[3] or 0}

    def current_session_streak(self, session_id: int) -> int:
        """从最近一次答案往前数连续答对的次数。"""
        rows = self._query(
            "SELECT quality FROM session_answers WHERE session_id=? ORDER BY id DESC",
            (session_id,),
        )
        streak = 0
        for (q,) in rows:
            if q >= 3:
                streak += 1
            else:
                break
        return streak

    def session_answers_detail(self, session_id: int) -> list[tuple]:
        """一次取回会话全部答题记录 (id, word_id, quality, is_new) 按 id 升序，
        供热路径在内存里计算 stats / streak / answered 集合，替代 3 次查询。"""
        return self._query(
            "SELECT id, word_id, quality, is_new FROM session_answers"
            " WHERE session_id=? ORDER BY id", (session_id,))

    def next_unanswered_card(self, session_id: int) -> Optional[dict]:
        """下一张未作答卡：重学队列优先，然后主卡。"""
        # 重学卡（未消费）优先
        rows = self._query(
            "SELECT r.word_id, r.is_new, r.position, w.word, w.phonetic, w.meaning,"
            " w.example, w.example_cn, w.example_video FROM session_retry r"
            " JOIN words w ON w.id = r.word_id"
            " WHERE r.session_id=? AND r.consumed=0"
            " ORDER BY r.position LIMIT 1", (session_id,))
        if not rows:
            rows = self._query(
                "SELECT c.word_id, c.is_new, c.position, w.word, w.phonetic, w.meaning,"
                " w.example, w.example_cn, w.example_video FROM session_cards c"
                " JOIN words w ON w.id = c.word_id"
                " WHERE c.session_id=? AND c.word_id NOT IN"
                " (SELECT word_id FROM session_answers WHERE session_id=?)"
                " ORDER BY c.position LIMIT 1",
                (session_id, session_id))
        if not rows:
            return None
        r = rows[0]
        d = {"word_id": r[0], "is_new": r[1], "position": r[2]}
        w = self._word_dict((r[0],) + r[3:9])  # 复用解析（example_video → dict）
        d.update({k: w[k] for k in ("word", "phonetic", "meaning", "example",
                                    "example_cn", "example_video")})
        return d

    def card_is_new(self, session_id: int, word_id: int) -> bool:
        rows = self._query(
            "SELECT is_new FROM session_cards WHERE session_id=? AND word_id=?",
            (session_id, word_id))
        return bool(rows[0][0]) if rows else False

    def session_card_count(self, session_id: int) -> int:
        rows = self._query("SELECT COUNT(*) FROM session_cards WHERE session_id=?", (session_id,))
        return rows[0][0]

    def _rollback(self):
        with self._lock:
            try:
                self._conn.rollback()
            except sqlite3.Error:  # 资源清理尽力而为
                pass

    # ---------- 每日统计 / 打卡 ----------

    def get_daily_stats(self, date_str: str) -> Optional[dict]:
        rows = self._query("SELECT * FROM daily_stats WHERE date=?", (date_str,))
        if not rows:
            return None
        row = rows[0]
        keys = ("date", "new_count", "review_count", "correct", "wrong", "study_seconds")
        return dict(zip(keys, row))

    # ---------- 练习会话持久化（服务重启不丢） ----------
    def upsert_practice_session(self, session_id: int, kind: str, state: str):
        self._exec(
            "INSERT INTO practice_sessions(session_id, kind, state, updated_at) VALUES(?,?,?,?)"
            " ON CONFLICT(session_id) DO UPDATE SET kind=excluded.kind, state=excluded.state, updated_at=excluded.updated_at",
            (session_id, kind, state, datetime.now().isoformat(timespec="seconds")))

    def practice_session(self, session_id: int):
        rows = self._query("SELECT kind, state FROM practice_sessions WHERE session_id=?", (session_id,))
        return rows[0] if rows else None

    def delete_practice_session(self, session_id: int):
        self._exec("DELETE FROM practice_sessions WHERE session_id=?", (session_id,))

    def tutorial_ex_done(self, tutorial_id: int):
        rows = self._query(
            "SELECT tutorial_id, score, total, best_streak, done_at"
            " FROM tutorial_ex_done WHERE tutorial_id=?", (tutorial_id,))
        return dict(zip(("tutorial_id", "score", "total", "best_streak", "done_at"), rows[0])) if rows else None

    def tutorial_ex_records(self, tutorial_id: int) -> list[dict]:
        rows = self._query(
            "SELECT q_idx, picked, correct, answer, explanation"
            " FROM tutorial_ex_records WHERE tutorial_id=? ORDER BY q_idx", (tutorial_id,))
        return [dict(zip(("q_idx", "picked", "correct", "answer", "explanation"), r)) for r in rows]

    def tutorial_follow_done(self, tutorial_id: int):
        rows = self._query(
            "SELECT tutorial_id, total, done_at FROM tutorial_follow_done WHERE tutorial_id=?", (tutorial_id,))
        return dict(zip(("tutorial_id", "total", "done_at"), rows[0])) if rows else None

    def tutorial_follow_records(self, tutorial_id: int) -> list[dict]:
        rows = self._query(
            "SELECT card_idx, picked, correct, answer, explanation"
            " FROM tutorial_follow_records WHERE tutorial_id=? ORDER BY card_idx", (tutorial_id,))
        return [dict(zip(("card_idx", "picked", "correct", "answer", "explanation"), r)) for r in rows]

    def save_tutorial_follow(self, tutorial_id: int, total: int, records: list[dict]) -> bool:
        """永久保存教程跟做（焊死：已存在则拒绝覆盖）。"""
        with self._lock:
            if self._conn.execute(
                    "SELECT 1 FROM tutorial_follow_done WHERE tutorial_id=?", (tutorial_id,)).fetchone():
                return False
            self._conn.execute(
                "INSERT INTO tutorial_follow_done(tutorial_id, total, done_at) VALUES(?,?,?)",
                (tutorial_id, total, datetime.now().isoformat(timespec="seconds")))
            for r in records:
                self._conn.execute(
                    "INSERT OR IGNORE INTO tutorial_follow_records"
                    "(tutorial_id, card_idx, picked, correct, answer, explanation)"
                    " VALUES(?,?,?,?,?,?)",
                    (tutorial_id, int(r.get("card_idx") or 0), (r.get("picked") or "").strip(),
                     1 if r.get("correct") else 0, (r.get("answer") or "").strip(),
                     (r.get("explanation") or "").strip()))
            self._conn.commit()
            return True

    def save_tutorial_ex(self, tutorial_id: int, score: int, total: int,
                         best_streak: int, records: list[dict]) -> bool:
        """永久保存教程随堂练习（焊死：已存在则拒绝覆盖，返回是否新增）。"""
        with self._lock:
            if self._conn.execute(
                    "SELECT 1 FROM tutorial_ex_done WHERE tutorial_id=?", (tutorial_id,)).fetchone():
                return False
            self._conn.execute(
                "INSERT INTO tutorial_ex_done(tutorial_id, score, total, best_streak, done_at)"
                " VALUES(?,?,?,?,?)",
                (tutorial_id, score, total, best_streak, datetime.now().isoformat(timespec="seconds")))
            for r in records:
                self._conn.execute(
                    "INSERT OR IGNORE INTO tutorial_ex_records"
                    "(tutorial_id, q_idx, picked, correct, answer, explanation)"
                    " VALUES(?,?,?,?,?,?)",
                    (tutorial_id, int(r.get("q_idx") or 0), (r.get("picked") or "").strip(),
                     1 if r.get("correct") else 0, (r.get("answer") or "").strip(),
                     (r.get("explanation") or "").strip()))
            self._conn.commit()
            return True

    def all_practice_sessions(self):
        return self._query("SELECT session_id, kind, state FROM practice_sessions")

    # ---------- 语法练习作答记录（去重 + 智能先易后难） ----------
    def grammar_seen_map(self) -> dict:
        """返回 {question_no: (seen, correct)}。"""
        rows = self._query("SELECT question_no, seen, correct FROM grammar_seen")
        return {r[0]: (r[1], r[2]) for r in rows}

    def record_grammar_answer(self, question_no: int, correct: bool):
        """记录一次作答：seen+1，答对则 correct+1。"""
        self._exec(
            "INSERT INTO grammar_seen(question_no, seen, correct, last_seen) VALUES(?,1,?,?)"
            " ON CONFLICT(question_no) DO UPDATE SET"
            " seen=grammar_seen.seen+1,"
            " correct=grammar_seen.correct+excluded.correct,"
            " last_seen=excluded.last_seen",
            (question_no, 1 if correct else 0, date.today().isoformat()))


    def record_practice_answer(self, qtype: str, correct: bool):
        """真题作答落库：阅读/完形/选词/七选五等计 correct/wrong（当日累计）。

        曾用分号拼接 INSERT;UPDATE 两条语句 → Python3.11 sqlite3 禁止单次 execute
        多语句，抛 ProgrammingError 被调用方 except 吞掉 → 统计静默全丢。
        改为单条 UPSERT（依赖 idx_practice_stats_qd 唯一索引）。
        """
        col = "correct" if correct else "wrong"
        self._exec(
            f"INSERT INTO practice_stats(qtype, {col}, date) VALUES(?,1,date('now','localtime'))"
            f" ON CONFLICT(qtype, date) DO UPDATE SET {col}=practice_stats.{col}+1",
            (qtype,))

    def record_selfcheck(self, qtype: str):
        """翻译/写作/篇章问答自评完成次数（当日累计）。同 record_practice_answer 修复。"""
        self._exec(
            "INSERT INTO practice_stats(qtype, selfcheck, date) VALUES(?,1,date('now','localtime'))"
            " ON CONFLICT(qtype, date) DO UPDATE SET selfcheck=practice_stats.selfcheck+1",
            (qtype,))

    def practice_stats_all(self) -> dict:
        """累计各题型作答统计：{qtype: {correct, wrong, selfcheck}}。"""
        out = {}
        for r in self._query("SELECT qtype, SUM(correct), SUM(wrong), SUM(selfcheck) FROM practice_stats GROUP BY qtype"):
            out[r[0]] = {"correct": r[1] or 0, "wrong": r[2] or 0, "selfcheck": r[3] or 0}
        return out

    def record_speak_attempt(self):
        """发音评分次数累计（当日）。同 record_practice_answer 修复。"""
        self._exec(
            "INSERT INTO speak_stats(attempts, date) VALUES(1, date('now','localtime'))"
            " ON CONFLICT(date) DO UPDATE SET attempts=speak_stats.attempts+1")

    def speak_attempts_total(self) -> int:
        r = self._query("SELECT COALESCE(SUM(attempts),0) FROM speak_stats")
        return r[0][0] if r else 0

    def upsert_daily_stats(self, date_str: str, new: int = 0, review: int = 0,
                           correct: int = 0, wrong: int = 0, seconds: int = 0):
        self._exec(
            "INSERT INTO daily_stats(date, new_count, review_count, correct, wrong, study_seconds)"
            " VALUES(?,?,?,?,?,?)"
            " ON CONFLICT(date) DO UPDATE SET"
            " new_count=daily_stats.new_count+excluded.new_count,"
            " review_count=daily_stats.review_count+excluded.review_count,"
            " correct=daily_stats.correct+excluded.correct,"
            " wrong=daily_stats.wrong+excluded.wrong,"
            " study_seconds=daily_stats.study_seconds+excluded.study_seconds",
            (date_str, new, review, correct, wrong, seconds),
        )

    def recent_days(self, n: int) -> list[dict]:
        rows = self._query(
            "SELECT date, new_count, review_count, correct, wrong, study_seconds"
            " FROM daily_stats ORDER BY date DESC LIMIT ?",
            (n,),
        )
        keys = ("date", "new_count", "review_count", "correct", "wrong", "study_seconds")
        return [dict(zip(keys, row)) for row in rows]

    def recent_dates(self, since: str) -> set[str]:
        """>= since 的有学习记录日期集合（calc_streak 单查询用）。"""
        rows = self._query("SELECT date FROM daily_stats WHERE date >= ?", (since,))
        return {r[0] for r in rows}

    def all_daily_history(self) -> list[dict]:
        """全历史每日统计（升序）—— 学习记录卡/汇总卡数据源。"""
        rows = self._query(
            "SELECT date, new_count, review_count, correct, wrong, study_seconds"
            " FROM daily_stats ORDER BY date ASC")
        keys = ("date", "new_count", "review_count", "correct", "wrong", "study_seconds")
        return [dict(zip(keys, row)) for row in rows]

    def synonym_done_today(self, date_str: str) -> bool:
        return bool(self._query("SELECT 1 FROM synonym_done WHERE date=?", (date_str,)))

    def mark_synonym_done(self, date_str: str) -> None:
        self._exec("INSERT OR IGNORE INTO synonym_done(date) VALUES(?)", (date_str,))
        self._commit()

    # ---------- 句子翻译(2026-10) ----------
    _TR_INTERVALS = (1, 3, 7, 15)   # 错句重练间隔(天); step>=4 视为掌握

    def translate_done_ids(self) -> set:
        """已出过的句子 id 集合(不重复出题)。"""
        return {r[0] for r in self._query("SELECT sid FROM translate_done")}

    def translate_get(self, sid: int):
        """一句翻译的作答状态(dict)或 None。"""
        rows = self._query("SELECT sid, mode, verdict, answer, ts, cause, due_date, step"
                           " FROM translate_done WHERE sid=?", (sid,))
        if not rows:
            return None
        return dict(zip(("sid", "mode", "verdict", "answer", "ts", "cause", "due_date", "step"), rows[0]))

    def translate_mark(self, sid: int, mode: str, verdict: str, answer: str, ts: str,
                       cause: str = "", due_date=None, step: int = 0) -> None:
        """记录一句翻译作答(含错因 + 下次复习日期 + 间隔级别)。"""
        self._exec("INSERT OR REPLACE INTO translate_done(sid, mode, verdict, answer, ts, cause, due_date, step)"
                   " VALUES(?,?,?,?,?,?,?,?)", (sid, mode, verdict, answer, ts, cause, due_date, step))
        self._commit()

    def translate_mistakes(self) -> list:
        """错题本: 所有待重练句(step<4), 按下次复习日期升序。"""
        rows = self._query("SELECT sid, mode, verdict, cause, due_date, step FROM translate_done"
                           " WHERE step<4 AND due_date IS NOT NULL ORDER BY due_date")
        keys = ("sid", "mode", "verdict", "cause", "due_date", "step")
        return [dict(zip(keys, r)) for r in rows]

    def translate_due(self, today: str) -> list:
        """到期需重练的错句(step<4 且 due_date<=今天)。"""
        rows = self._query("SELECT sid, mode, verdict, cause, due_date, step FROM translate_done"
                           " WHERE step<4 AND due_date IS NOT NULL AND due_date<=? ORDER BY due_date", (today,))
        keys = ("sid", "mode", "verdict", "cause", "due_date", "step")
        return [dict(zip(keys, r)) for r in rows]

    def translate_stats(self) -> dict:
        """翻译练习统计: 已练句数 + 各档位 + 待复习错句数。"""
        rows = self._query("SELECT verdict, COUNT(*) FROM translate_done GROUP BY verdict")
        d = {r[0]: r[1] for r in rows}
        due = self._query("SELECT COUNT(*) FROM translate_done WHERE step<4 AND due_date IS NOT NULL")
        return {"total": sum(d.values()), "correct": d.get("correct", 0),
                "partial": d.get("partial", 0), "wrong": d.get("wrong", 0),
                "mistakes": (due[0][0] if due else 0)}

    def translate_log_add(self, sid: int, mode: str, answer: str, verdict: str,
                          cause: str, ts: str, analysis: str = "", tense: str = "",
                          pattern: str = "", comment: str = "") -> None:
        """记一条答题历史(每次作答都存, 不覆盖; analysis 为 JSON 数组文本)。"""
        self._exec("INSERT INTO translate_log(sid, mode, answer, verdict, cause, ts,"
                   " analysis, tense, pattern, comment) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (sid, mode, answer, verdict, cause, ts, analysis, tense, pattern, comment))
        self._commit()

    def translate_log_list(self, limit: int = 100) -> list:
        """答题历史(倒序, 含解析)。"""
        rows = self._query("SELECT id, sid, mode, answer, verdict, cause, ts,"
                           " analysis, tense, pattern, comment FROM translate_log"
                           " ORDER BY id DESC LIMIT ?", (limit,))
        keys = ("id", "sid", "mode", "answer", "verdict", "cause", "ts",
                "analysis", "tense", "pattern", "comment")
        return [dict(zip(keys, r)) for r in rows]

    def translate_log_get(self, log_id: int) -> Optional[dict]:
        """单条答题历史。"""
        rows = self._query("SELECT id, sid, mode, answer, verdict, cause, ts,"
                           " analysis, tense, pattern, comment FROM translate_log WHERE id = ?", (log_id,))
        keys = ("id", "sid", "mode", "answer", "verdict", "cause", "ts",
                "analysis", "tense", "pattern", "comment")
        return dict(zip(keys, rows[0])) if rows else None

    def translate_log_set_analysis(self, log_id: int, analysis: str, tense: str,
                                   pattern: str, comment: str) -> None:
        """补写解析(对老记录现场补生成时用)。"""
        self._exec("UPDATE translate_log SET analysis=?, tense=?, pattern=?, comment=? WHERE id=?",
                   (analysis, tense, pattern, comment, log_id))
        self._commit()

    def translate_log_count(self) -> int:
        rows = self._query("SELECT COUNT(*) FROM translate_log")
        return rows[0][0] if rows else 0

    def translate_log_stats(self) -> dict:
        """作答历史统计(基于 translate_log 全量; 口径=每次作答一条)。"""
        rows = self._query("SELECT verdict, COUNT(*) FROM translate_log GROUP BY verdict")
        d = {r[0]: r[1] for r in rows}
        t = self._query("SELECT COUNT(*) FROM translate_log WHERE ts LIKE ?",
                        (date.today().isoformat() + "%",))
        return {"total": sum(d.values()), "correct": d.get("correct", 0),
                "partial": d.get("partial", 0), "wrong": d.get("wrong", 0),
                "today": (t[0][0] if t else 0)}

    def translate_daily(self, date_str: str) -> dict:
        """某日翻译练习统计(从答题历史算, 供学习记录页)。"""
        rows = self._query("SELECT verdict, COUNT(*) FROM translate_log WHERE ts LIKE ? GROUP BY verdict",
                           (date_str + "%",))
        d = {r[0]: r[1] for r in rows}
        return {"total": sum(d.values()), "correct": d.get("correct", 0),
                "partial": d.get("partial", 0), "wrong": d.get("wrong", 0)}

    def phrase_get(self, phrase: str):
        """固定搭配复习状态(dict)或 None。含 FSRS 字段。"""
        row = self._query(
            "SELECT due_date, interval_days, reps, last_review, correct, wrong,"
            " stability, difficulty, fsrs_state, fsrs_step, lapses FROM phrase_review WHERE phrase=?",
            (phrase,))
        if not row:
            return None
        return dict(zip(("due_date", "interval_days", "reps", "last_review", "correct", "wrong",
                         "stability", "difficulty", "fsrs_state", "fsrs_step", "lapses"), row[0]))

    def phrase_set(self, phrase: str, due_date: str, interval_days: int, reps: int,
                   last_review: str, correct: int, wrong: int,
                   stability=None, difficulty=None, fsrs_state: int = 1,
                   fsrs_step: int = 0, lapses: int = 0) -> None:
        self._exec(
            "INSERT INTO phrase_review(phrase, due_date, interval_days, reps, last_review, correct, wrong,"
            " stability, difficulty, fsrs_state, fsrs_step, lapses) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(phrase) DO UPDATE SET due_date=excluded.due_date, "
            "interval_days=excluded.interval_days, reps=excluded.reps, last_review=excluded.last_review, "
            "correct=excluded.correct, wrong=excluded.wrong, stability=excluded.stability, "
            "difficulty=excluded.difficulty, fsrs_state=excluded.fsrs_state, "
            "fsrs_step=excluded.fsrs_step, lapses=excluded.lapses",
            (phrase, due_date, interval_days, reps, last_review, correct, wrong,
             stability, difficulty, fsrs_state, fsrs_step, lapses))

    def phrase_all_states(self) -> dict:
        """phrase -> {due_date, interval_days, reps, last_review, correct, wrong}"""
        out = {}
        for r in self._query("SELECT phrase, due_date, interval_days, reps, last_review, correct, wrong FROM phrase_review"):
            out[r[0]] = dict(zip(("due_date", "interval_days", "reps", "last_review", "correct", "wrong"), r[1:]))
        return out

    def phrase_done_today(self, date_str: str) -> bool:
        return bool(self._query("SELECT 1 FROM phrase_done WHERE date=?", (date_str,)))

    def mark_phrase_done(self, date_str: str) -> None:
        self._exec("INSERT OR IGNORE INTO phrase_done(date) VALUES(?)", (date_str,))
        self._commit()

    def phrase_done_count(self) -> int:
        row = self._query("SELECT COUNT(*) FROM phrase_done")
        return row[0][0] if row else 0

    def synonym_done_count(self) -> int:
        rows = self._query("SELECT COUNT(*) FROM synonym_done")
        return rows[0][0]

    def today_words(self, date_str: str) -> list[dict]:
        """某天背过的单词明细（去重，含是否新词/答对次数）。"""
        rows = self._query(
            "SELECT w.word, w.meaning, MAX(a.is_new) AS is_new,"
            " SUM(CASE WHEN a.quality >= 4 THEN 1 ELSE 0 END) AS ok,"
            " COUNT(*) AS cnt, MIN(a.id) AS first_id"
            " FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " JOIN words w ON w.id = a.word_id"
            " WHERE date(s.started_at) = ?"
            " GROUP BY w.word ORDER BY first_id",
            (date_str,))
        return [{"word": r[0], "meaning": r[1], "is_new": bool(r[2]),
                 "correct": r[3] or 0, "total": r[4] or 0} for r in rows]

    def days_with_words(self) -> list[dict]:
        """全历史逐日单词明细（路径线总览页数据源，升序）。"""
        rows = self._query(
            "SELECT date(s.started_at) AS d, w.word, w.meaning,"
            " MAX(a.is_new) AS is_new,"
            " SUM(CASE WHEN a.quality >= 4 THEN 1 ELSE 0 END) AS ok,"
            " COUNT(*) AS cnt"
            " FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " JOIN words w ON w.id = a.word_id"
            " GROUP BY d, w.word"
            " ORDER BY d ASC, MIN(a.id) ASC")
        days = {}
        for r in rows:
            days.setdefault(r[0], []).append({
                "word": r[1], "meaning": r[2], "is_new": bool(r[3]),
                "correct": r[4] or 0, "total": r[5] or 0})
        stats = {r[0]: (r[1], r[2]) for r in self._query(
            "SELECT date, new_count, review_count FROM daily_stats ORDER BY date ASC")}
        return [{"date": d, "new_count": stats.get(d, (0, 0))[0],
                 "review_count": stats.get(d, (0, 0))[1], "words": days[d]}
                for d in sorted(days)]


    def words_by_ids(self, ids: list[int]) -> list[dict]:
        """按 id 列表批量取词(保持传入顺序)。"""
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn, example_video,"
            " mnemonic, deck_id FROM words WHERE id IN (" + marks + ")", tuple(ids))
        out = {}
        for r in rows:
            d = self._word_dict(r)
            if len(r) > 8:
                d["deck_id"] = r[8]
            out[r[0]] = d
        return [out[x] for x in ids if x in out]

    def get_word_by_id(self, word_id: int) -> Optional[dict]:
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn, example_video, mnemonic"
            " FROM words WHERE id=?", (word_id,))
        if not rows:
            return None
        return self._word_dict(rows[0])

    def find_word_in_any_deck(self, word: str) -> Optional[dict]:
        """跨全部词库精确查词(命中则复用释义/音标/例句)。"""
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn FROM words"
            " WHERE lower(word)=? ORDER BY deck_id LIMIT 1", (word.strip().lower(),))
        if not rows:
            return None
        r = rows[0]
        return {"word_id": r[0], "word": r[1], "phonetic": r[2], "meaning": r[3],
                "example": r[4], "example_cn": r[5]}

    def mark_review_due_today(self, word_id: int, due_date: str):
        """把单词置为今日到期（新卡首次进入复习队列，n=0/间隔0/今日到期）。"""
        with self._lock:
            rows = self._conn.execute(
                "SELECT word_id FROM review_state WHERE word_id=?", (word_id,)).fetchall()
            if not rows:
                self._conn.execute(
                    "INSERT INTO review_state(word_id, n, interval_days, ease, due_date,"
                    " consecutive_correct, consecutive_wrong, mastered)"
                    " VALUES(?,0,0,2.5,?,0,0,0)", (word_id, due_date))
            else:
                # 已有状态：仅当到期日在未来时才拉回今日（不重置已掌握进度）
                self._conn.execute(
                    "UPDATE review_state SET due_date=? WHERE word_id=? AND due_date > ?",
                    (due_date, word_id, due_date))
            self._conn.commit()

    # ---------- 自建练习题库（拍照识别/手动添加） ----------
    def add_custom_questions(self, items: list[dict]) -> list[int]:
        """批量写入自建练习题目，返回写入的 id 列表。"""
        with self._lock:
            ids = []
            for it in items:
                q = (it.get("question") or "").strip()
                if not q:
                    continue
                cur = self._conn.execute(
                    "INSERT INTO custom_questions(question, options, correct_answer, explanation, category, image_path, source, context, qtype, difficulty)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (q, json.dumps(it.get("options") or {}, ensure_ascii=False),
                     (it.get("correct_answer") or "").strip(),
                     (it.get("explanation") or "").strip(),
                     (it.get("category") or "").strip(),
                     (it.get("image_path") or "").strip(),
                     (it.get("source") or "").strip(),
                     (it.get("context") or "").strip(),
                     (it.get("qtype") or "").strip(),
                     int(it.get("difficulty") if it.get("difficulty") is not None else 2)))
                ids.append(cur.lastrowid)
            self._conn.commit()
            return ids

    def custom_question(self, qid: int) -> dict | None:
        """按 id 取单道自建题（最新数据，含大题干 context）。"""
        rows = self._query(
            "SELECT id, question, options, correct_answer, explanation, category, image_path, source, context, qtype, difficulty, created_at"
            " FROM custom_questions WHERE id=?", (qid,))
        if not rows:
            return None
        r = rows[0]
        opts = {}
        try:
            opts = json.loads(r[2] or "{}")
        except (ValueError, TypeError):
            opts = {}
        return {"id": r[0], "question": r[1], "options": opts,
                "correct_answer": r[3] or "", "explanation": r[4] or "",
                "category": r[5] or "", "image_path": r[6] or "",
                "source": r[7] or "", "context": r[8] or "", "qtype": r[9] or "",
                "difficulty": r[10] or 2, "created_at": r[11] or ""}


    def custom_questions(self, limit: int = 100, offset: int = 0) -> list[dict]:
        rows = self._query(
            "SELECT id, question, options, correct_answer, explanation, category, image_path, source, context, qtype, difficulty, created_at"
            " FROM custom_questions ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))
        out = []
        for r in rows:
            opts = {}
            try:
                opts = json.loads(r[2] or "{}")
            except (ValueError, TypeError):
                opts = {}
            out.append({"id": r[0], "question": r[1], "options": opts,
                        "correct_answer": r[3] or "", "explanation": r[4] or "",
                        "category": r[5] or "", "image_path": r[6] or "",
                        "source": r[7] or "", "context": r[8] or "",
                        "qtype": r[9] or "",
                        "difficulty": r[10] if isinstance(r[10], int) else 2,
                        "created_at": r[11] or ""})
        return out

    def count_custom_questions(self) -> int:
        rows = self._query("SELECT COUNT(*) FROM custom_questions")
        return rows[0][0] if rows else 0

    def custom_sets(self) -> list[dict]:
        """自建题库按套（source）分组：一个文档 = 一套。

        附带答案覆盖统计(no_ans): 有选项但 correct_answer 为空的题无法判题,
        前端据此展示"答案未导入"徽章并引导先导入答案。
        """
        rows = self._query(
            "SELECT source, COUNT(*), MAX(id),"
            " SUM(CASE WHEN correct_answer IS NOT NULL AND correct_answer != ''"
            "          THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN (correct_answer IS NULL OR correct_answer = '')"
            "          AND options IS NOT NULL AND options NOT IN ('', '{}')"
            "          THEN 1 ELSE 0 END)"
            " FROM custom_questions GROUP BY source ORDER BY MAX(id) DESC")
        return [{"source": r[0] or "", "count": r[1], "last_id": r[2],
                 "with_ans": r[3] or 0, "no_ans": r[4] or 0} for r in rows]

    def update_custom_answer(self, qid: int, correct_answer: str, explanation: str = "") -> bool:
        """填入自建题的正确答案与解析（答案导入）。"""
        with self._lock:
            cur = self._conn.execute(
                "UPDATE custom_questions SET correct_answer=?, explanation=? WHERE id=?",
                (correct_answer, explanation, qid))
            self._conn.commit()
            return cur.rowcount > 0

    def update_custom_meta(self, qid: int, qtype: str | None = None,
                           difficulty: int | None = None,
                           category: str | None = None,
                           correct_answer: str | None = None,
                           explanation: str | None = None) -> bool:
        """逐题校对：改题型/难度/考点/答案/解析（超星式逐题编辑）。"""
        sets, params = [], []
        if qtype is not None:
            sets.append("qtype=?")
            params.append((qtype or "").strip())
        if difficulty is not None:
            sets.append("difficulty=?")
            params.append(max(1, min(int(difficulty), 3)))
        if category is not None:
            sets.append("category=?")
            params.append((category or "").strip())
        if correct_answer is not None:
            sets.append("correct_answer=?")
            params.append((correct_answer or "").strip())
        if explanation is not None:
            sets.append("explanation=?")
            params.append((explanation or "").strip())
        if not sets:
            return False
        params.append(qid)
        with self._lock:
            cur = self._conn.execute(
                f"UPDATE custom_questions SET {', '.join(sets)} WHERE id=?", tuple(params))
            self._conn.commit()
            return cur.rowcount > 0

    def custom_compose(self, qtypes: list | None = None,
                       difficulty_min: int = 1, difficulty_max: int = 3,
                       source: str = "", limit: int = 20) -> list[dict]:
        """智能组卷：按题型+难度从自建题库抽题（超星式组卷）。"""
        cond, params = [], []
        if qtypes:
            ph = ",".join("?" for _ in qtypes)
            cond.append(f"qtype IN ({ph})")
            params.extend(qtypes)
        if difficulty_min is not None and difficulty_max is not None:
            cond.append("difficulty BETWEEN ? AND ?")
            params.extend([max(1, int(difficulty_min)), min(3, int(difficulty_max))])
        if source:
            cond.append("source=?")
            params.append(source)
        sql = ("SELECT id, question, options, correct_answer, explanation, category, image_path, source, context, qtype, difficulty, created_at"
               " FROM custom_questions")
        if cond:
            sql += " WHERE " + " AND ".join(cond)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        rows = self._query(sql, tuple(params))
        out = []
        for r in rows:
            opts = {}
            try:
                opts = json.loads(r[2] or "{}")
            except (ValueError, TypeError):
                opts = {}
            out.append({"id": r[0], "question": r[1], "options": opts,
                        "correct_answer": r[3] or "", "explanation": r[4] or "",
                        "category": r[5] or "", "image_path": r[6] or "",
                        "source": r[7] or "", "context": r[8] or "",
                        "qtype": r[9] or "",
                        "difficulty": r[10] if isinstance(r[10], int) else 2,
                        "created_at": r[11] or ""})
        return out

    def delete_custom_question(self, qid: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM custom_questions WHERE id=?", (qid,))
            self._conn.commit()
            return cur.rowcount > 0

    # ---------- 睡前晨间 / 生成效应 ----------

    def rhythm_done(self, date_str: str, kind: str) -> bool:
        rows = self._query("SELECT done FROM rhythm_log WHERE date=? AND kind=?", (date_str, kind))
        return bool(rows and rows[0][0])

    def mark_rhythm_done(self, date_str: str, kind: str, word_count: int = 0) -> None:
        self._execute(
            "INSERT INTO rhythm_log (date, kind, done, word_count) VALUES (?,?,1,?)"
            " ON CONFLICT(date, kind) DO UPDATE SET done=1, word_count=excluded.word_count",
            (date_str, kind, word_count))
        self._commit()

    def learned_count(self) -> int:
        rows = self._query("SELECT COUNT(*) FROM review_state")
        return rows[0][0]

    def mastered_count(self) -> int:
        rows = self._query("SELECT COUNT(*) FROM review_state WHERE mastered=1")
        return rows[0][0]

    def deck_progress(self, deck_id: int) -> dict:
        """某词库学习进度：total 总词数 / learned 已学 / mastered 已掌握（智能分层用）。"""
        total = self._query("SELECT COUNT(*) FROM words WHERE deck_id=?", (deck_id,))[0][0]
        learned = self._query(
            "SELECT COUNT(*) FROM review_state r JOIN words w ON w.id = r.word_id"
            " WHERE w.deck_id=?", (deck_id,))[0][0]
        mastered = self._query(
            "SELECT COUNT(*) FROM review_state r JOIN words w ON w.id = r.word_id"
            " WHERE w.deck_id=? AND r.mastered=1", (deck_id,))[0][0]
        return {"total": total, "learned": learned, "mastered": mastered}
