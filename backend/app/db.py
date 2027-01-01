# -*- coding: utf-8 -*-
"""SQLite 存储层：三档词库 + 复习状态 + 学习会话 + 每日统计。
单连接 + threading.Lock（FastAPI 线程池安全），写失败静默降级。
"""
import json
import os
import re
import sqlite3
import threading
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Optional

from .vocab import LEVEL_META, load_level, VISIBLE_DECKS
from .core.sm2 import DEFAULT_EASE
from .core import eligibility, flags

# 背单词屏蔽：长度≤3（"三位数"）+ 过于基础的功能词（代词/be/助动词/情态/介词/疑问词/数字序数）。
# 这类词学渣也绝不可能不会，出现在卡片里只会浪费时间。
BLOCKED_WORDS = frozenset("""
this that these those they them their there here where what when which who why how
being been have has had does could would should might must shall
about after before between because through under upon into with without from
first second third four five seven eight nine
""".split())

_SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS tutorial_progress (
  tutorial_id INTEGER PRIMARY KEY,
  done INTEGER DEFAULT 0,
  speed INTEGER DEFAULT 0,
  ex_best INTEGER,
  ex_total INTEGER,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS essay_reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  prompt TEXT DEFAULT '',
  essay TEXT DEFAULT '',
  review TEXT DEFAULT '',
  source TEXT DEFAULT '',
  created_at TEXT
);
"""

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
  image_url TEXT DEFAULT '',
  image_thumb TEXT DEFAULT '',
  image_tags TEXT DEFAULT '',
  image_query TEXT DEFAULT '',
  image_audit INTEGER,
  image_audit_note TEXT DEFAULT '',
  image_audit2 INTEGER,
  image_prompt TEXT DEFAULT '',
  image_source TEXT DEFAULT '',
  image_manual INTEGER,
  image_audit3 INTEGER,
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
  lapses INTEGER DEFAULT 0,
  mastery_lapses INTEGER DEFAULT 0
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
CREATE TABLE IF NOT EXISTS learning_pins (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  word_key TEXT UNIQUE NOT NULL,
  word_id INTEGER NOT NULL DEFAULT 0,
  source TEXT DEFAULT 'search',
  collected INTEGER DEFAULT 0,
  new_word INTEGER DEFAULT 0,
  state TEXT DEFAULT 'pending',
  created_at TEXT DEFAULT '',
  updated_at TEXT DEFAULT '',
  released_at TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_learning_pins_state ON learning_pins(state);
CREATE TABLE IF NOT EXISTS session_answers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  word_id INTEGER NOT NULL,
  quality INTEGER NOT NULL,
  response_time_ms INTEGER DEFAULT 0,
  is_new INTEGER DEFAULT 0,
  answered_at TEXT DEFAULT '',
  event_type TEXT DEFAULT 'legacy',
  is_formal INTEGER DEFAULT 1,
  modality TEXT DEFAULT 'recall'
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
  study_seconds INTEGER DEFAULT 0,
  source TEXT DEFAULT 'legacy'   -- answers=由逐卡记录重算（可对账）/ legacy=无逐卡记录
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
CREATE TABLE IF NOT EXISTS translate_request (
  request_id TEXT PRIMARY KEY,
  sid INTEGER,
  mode TEXT,
  answer TEXT,
  result TEXT,
  ts TEXT
);
CREATE TABLE IF NOT EXISTS phrase_request (
  request_id TEXT PRIMARY KEY,
  phrase TEXT,
  result TEXT,
  ts TEXT
);
CREATE TABLE IF NOT EXISTS phrase_event (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  phrase TEXT NOT NULL,
  rating INTEGER NOT NULL,
  formal INTEGER NOT NULL DEFAULT 1,
  day TEXT NOT NULL,
  ts TEXT NOT NULL,
  request_id TEXT,
  due_after TEXT,
  interval_days INTEGER
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_phrase_event_req ON phrase_event(request_id)
  WHERE request_id IS NOT NULL AND request_id <> '';
CREATE UNIQUE INDEX IF NOT EXISTS ux_phrase_event_formal ON phrase_event(phrase, day)
  WHERE formal = 1;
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
  consumed INTEGER DEFAULT 0,
  ready_after INTEGER DEFAULT 0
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
  last_wrong_at TEXT DEFAULT '',
  last_correct_date TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_wrongs_mastered ON wrong_questions(mastered);
CREATE TABLE IF NOT EXISTS miss_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  wrong_id INTEGER NOT NULL,
  ts TEXT DEFAULT (datetime('now','localtime')),
  user_answer TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_miss_events_wrong ON miss_events(wrong_id);

CREATE TABLE IF NOT EXISTS grammar_seen (
  question_no INTEGER PRIMARY KEY,
  seen INTEGER NOT NULL DEFAULT 0,
  correct INTEGER NOT NULL DEFAULT 0,
  last_seen TEXT DEFAULT '',
  due_date TEXT DEFAULT '',
  interval_days INTEGER DEFAULT 0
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
CREATE TABLE IF NOT EXISTS practice_timing (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  question_no INTEGER NOT NULL,
  elapsed_ms INTEGER NOT NULL DEFAULT 0,
  created_at TEXT DEFAULT (datetime('now','localtime'))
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
        self.db_path = db_path
        self._conn = sqlite3.connect(db_path, check_same_thread=False, timeout=10)
        self._lock = threading.RLock()
        self._lib_words: set | None = None  # 词库全部小写词集合（变形还原用）
        # WAL: 读写并发不互斥；synchronous=NORMAL: 写性能提升且崩溃安全
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.executescript(_SCHEMA)
        self._conn.executescript(_SCHEMA_V2)   # 2026-11-25: 教程进度上云 + 作文批改历史
        # 周测暂停列（2026-12-19）：退出测评时保存剩余秒数，回来续拼
        try:
            _wkcols = {r[1] for r in self._conn.execute("PRAGMA table_info(weekly_questions)").fetchall()}
            if _wkcols:
                if "paused" not in _wkcols:
                    self._conn.execute("ALTER TABLE weekly_questions ADD COLUMN paused INTEGER DEFAULT 0")
                if "remaining_ms" not in _wkcols:
                    self._conn.execute("ALTER TABLE weekly_questions ADD COLUMN remaining_ms REAL")
            _wacols = {r[1] for r in self._conn.execute("PRAGMA table_info(weekly_assessments)").fetchall()}
            if _wacols and "freeze_at" not in _wacols:
                self._conn.execute("ALTER TABLE weekly_assessments ADD COLUMN freeze_at TEXT DEFAULT ''")
        except Exception:
            pass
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
        # daily_stats.source（2026-12-03）：标注该日统计来自逐卡重算(answers)还是历史(legacy)。
        _dcols = {r[1] for r in self._conn.execute("PRAGMA table_info(daily_stats)").fetchall()}
        if "source" not in _dcols:
            self._conn.execute("ALTER TABLE daily_stats ADD COLUMN source TEXT DEFAULT 'legacy'")
                # 性能（2026-12-05）：能力/保持率查询按 (word_id, answered_at) 走索引
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_answers_word_time"
            " ON session_answers(word_id, answered_at)")
                # V3 能力模型（2026-12-05）：四维能力事件 / 聚合 / 延迟验证。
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
            CREATE TABLE IF NOT EXISTS retention_probe(
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              word_id INTEGER NOT NULL,
              ts TEXT NOT NULL,
              source TEXT NOT NULL,
              elapsed_days REAL DEFAULT 0,
              predicted_r REAL,
              correct INTEGER DEFAULT 0,
              quality INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_retention_probe_ts ON retention_probe(ts);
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
            CREATE TABLE IF NOT EXISTS reading_explanations(
                pid INTEGER NOT NULL,
                question_no TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'ai_draft',
                evidence TEXT DEFAULT '',
                analysis TEXT DEFAULT '',
                wrong_options TEXT DEFAULT '',
                causes TEXT DEFAULT '',
                model TEXT DEFAULT '',
                created_at TEXT DEFAULT '',
                PRIMARY KEY(pid, question_no)
            );
            CREATE TABLE IF NOT EXISTS reading_causes(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pid INTEGER NOT NULL,
                question_no TEXT NOT NULL,
                choice TEXT DEFAULT '',
                causes TEXT DEFAULT '',
                ts TEXT DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_reading_causes_q ON reading_causes(pid, question_no);
        """)
        # V2.1 抽词可观测性（2026-12-05）：每张卡的选择原因 + 会话规则版本。
        _sc2 = {r[1] for r in self._conn.execute("PRAGMA table_info(session_cards)").fetchall()}
        if "reason" not in _sc2:
            self._conn.execute("ALTER TABLE session_cards ADD COLUMN reason TEXT DEFAULT ''")
        _ss2 = {r[1] for r in self._conn.execute("PRAGMA table_info(study_sessions)").fetchall()}
        if "rule_version" not in _ss2:
            self._conn.execute("ALTER TABLE study_sessions ADD COLUMN rule_version TEXT DEFAULT ''")
                # 结算台账（2026-12-03 严谨化）：按 (session_id, date) 记录已入账数量，
        # 结算只写「增量」，重复结算 = 0 增量；中途续学补答也能正确补记。
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS daily_settlements("
            " session_id INTEGER NOT NULL, date TEXT NOT NULL,"
            " new_count INTEGER DEFAULT 0, review_count INTEGER DEFAULT 0,"
            " correct INTEGER DEFAULT 0, wrong INTEGER DEFAULT 0,"
            " PRIMARY KEY(session_id, date))")
                # 结算幂等（2026-12-03）：study_sessions.settled_at 记录「已写入每日统计」，
        # 防止会话被重新打开/重复收尾时 daily_stats 累加两次（曾导致 12-01 多算 13 张）。
        _scols = {r[1] for r in self._conn.execute("PRAGMA table_info(study_sessions)").fetchall()}
        if "settled_at" not in _scols:
            self._conn.execute("ALTER TABLE study_sessions ADD COLUMN settled_at TEXT DEFAULT ''")
                # V3 回访卡（2026-12-01）：session_cards 增 is_recall，标记「老词抽查」卡。
        _ccols = {r[1] for r in self._conn.execute("PRAGMA table_info(session_cards)").fetchall()}
        if "is_recall" not in _ccols:
            self._conn.execute("ALTER TABLE session_cards ADD COLUMN is_recall INTEGER DEFAULT 0")
        # 2026-12：答错重学卡要隔开若干张再出现（不再下一张立刻重复）
        _rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(session_retry)").fetchall()}
        if "ready_after" not in _rcols:
            self._conn.execute("ALTER TABLE session_retry ADD COLUMN ready_after INTEGER DEFAULT 0")
                # V3 B2 迁移（2026-12-01）：客观行为列（评分校准）。
        # first_try_correct: 1=首次提交即对, 0=首错, -1=未上报/不适用
        # attempts: 提交次数（含本次）; saw_answer: 是否点了「看答案」; hints_used: 提示使用次数
        acols = {r[1] for r in self._conn.execute("PRAGMA table_info(session_answers)").fetchall()}
        for _ac, _ddl in (("first_try_correct", "INTEGER DEFAULT -1"),
                          ("attempts", "INTEGER DEFAULT 1"),
                          ("saw_answer", "INTEGER DEFAULT 0"),
                          ("hints_used", "INTEGER DEFAULT 0")):
            if _ac not in acols:
                self._conn.execute(f"ALTER TABLE session_answers ADD COLUMN {_ac} {_ddl}")
                # wrong_questions 迁移：老库无 context 列（大题干/原文材料）
        wcols = {r[1] for r in self._conn.execute("PRAGMA table_info(wrong_questions)").fetchall()}
        if "context" not in wcols:
            self._conn.execute("ALTER TABLE wrong_questions ADD COLUMN context TEXT DEFAULT ''")
        if "last_correct_date" not in wcols:
            self._conn.execute("ALTER TABLE wrong_questions ADD COLUMN last_correct_date TEXT DEFAULT ''")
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
        # 2026-12 图像智能：可审核资产状态 + 元数据（全部 additive）
        _wcols = {r[1] for r in self._conn.execute("PRAGMA table_info(words)").fetchall()}
        _img_add = [
            ("image_status", "TEXT DEFAULT ''"),
            ("image_category", "TEXT DEFAULT ''"),
            ("image_eligibility", "TEXT DEFAULT ''"),
            ("image_pos", "TEXT DEFAULT ''"),
            ("image_sense", "TEXT DEFAULT ''"),
            ("image_license", "TEXT DEFAULT ''"),
            ("image_author", "TEXT DEFAULT ''"),
            ("image_source_url", "TEXT DEFAULT ''"),
            ("image_width", "INTEGER DEFAULT 0"),
            ("image_height", "INTEGER DEFAULT 0"),
            ("image_sha256", "TEXT DEFAULT ''"),
            ("image_phash", "TEXT DEFAULT ''"),
            ("image_retrieved_at", "TEXT DEFAULT ''"),
            ("image_reviewed_at", "TEXT DEFAULT ''"),
            ("image_validation_version", "TEXT DEFAULT ''"),
            ("image_validation_reason", "TEXT DEFAULT ''"),
            ("image_license_status", "TEXT DEFAULT ''"),
        ]
        _added_status = "image_status" not in _wcols
        for _col, _ddl in _img_add:
            if _col not in _wcols:
                self._conn.execute(f"ALTER TABLE words ADD COLUMN {_col} {_ddl}")
        if _added_status:
            # 按现有审核规则回填状态：通过→approved，人工否决→rejected，其余→pending_review
            self._conn.execute(
                "UPDATE words SET image_status = CASE"
                " WHEN COALESCE(image_url,'')='' THEN ''"
                " WHEN image_manual=0 THEN 'rejected'"
                " WHEN image_manual=1 THEN 'approved'"
                " WHEN image_audit=1 OR COALESCE(image_audit3,0)=1"
                "   OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1)"
                "   THEN 'approved'"
                " ELSE 'pending_review' END")
            self._conn.execute(
                "UPDATE words SET image_license = CASE"
                " WHEN LOWER(COALESCE(image_source,'')) LIKE 'pixabay%' THEN 'Pixabay Content License'"
                " WHEN image_source='ai' THEN 'AI generated (CogView-3-Flash) — project-owned output'"
                " WHEN image_source='wikimedia' THEN 'Wikimedia Commons (verify per file)'"
                " ELSE COALESCE(image_license,'') END"
                " WHERE COALESCE(image_url,'')<>''")
            self._conn.execute(
                "UPDATE words SET image_retrieved_at=COALESCE(NULLIF(image_retrieved_at,''),"
                " datetime('now','localtime')) WHERE COALESCE(image_url,'')<>''")
        # 2026-12 每周测评（additive，可回滚）
        self._conn.executescript("""
        CREATE TABLE IF NOT EXISTS weekly_assessments (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_key TEXT NOT NULL DEFAULT 'local',
          week_start TEXT NOT NULL,
          week_end TEXT NOT NULL,
          timezone TEXT NOT NULL DEFAULT 'Asia/Shanghai',
          status TEXT NOT NULL DEFAULT 'in_progress',
          created_at TEXT DEFAULT '',
          started_at TEXT DEFAULT '',
          submitted_at TEXT DEFAULT '',
          total_questions INTEGER DEFAULT 0,
          score INTEGER DEFAULT 0,
          snapshot_json TEXT DEFAULT '',
          report_json TEXT DEFAULT '',
          freeze_at TEXT DEFAULT '',
          UNIQUE(user_key, week_start)
        );
        CREATE TABLE IF NOT EXISTS weekly_questions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          assessment_id INTEGER NOT NULL,
          seq INTEGER NOT NULL,
          section TEXT NOT NULL,
          direction TEXT DEFAULT '',
          word_id INTEGER,
          prompt TEXT DEFAULT '',
          answer_json TEXT DEFAULT '',
          started_ts REAL,
          deadline_ts REAL,
          answered_ts REAL,
          answered INTEGER DEFAULT 0,
          response TEXT DEFAULT '',
          status TEXT DEFAULT 'pending',
          correct INTEGER DEFAULT -1,
          score REAL DEFAULT 0,
          feedback TEXT DEFAULT '',
          paused INTEGER DEFAULT 0,
          remaining_ms REAL,
          UNIQUE(assessment_id, seq)
        );
        CREATE TABLE IF NOT EXISTS weekly_remediation (
          user_key TEXT NOT NULL,
          word_id INTEGER NOT NULL,
          state TEXT DEFAULT 'open',
          first_failed_week TEXT DEFAULT '',
          last_failed_week TEXT DEFAULT '',
          fail_count INTEGER DEFAULT 0,
          last_failed_direction TEXT DEFAULT '',
          consecutive_passes INTEGER DEFAULT 0,
          cleared_week TEXT DEFAULT '',
          PRIMARY KEY(user_key, word_id)
        );
        CREATE TABLE IF NOT EXISTS weekly_remediation_applied (
          user_key TEXT NOT NULL,
          word_id INTEGER NOT NULL,
          week_start TEXT NOT NULL,
          outcome TEXT DEFAULT '',
          PRIMARY KEY(user_key, word_id, week_start)
        );
        CREATE INDEX IF NOT EXISTS idx_weekly_q_asset ON weekly_questions(assessment_id, seq);
        CREATE INDEX IF NOT EXISTS idx_weekly_answers_word_date
          ON session_answers(word_id, answered_at);
        """)
        # V3 迁移（2026-12-01）：掌握状态机（与 FSRS 调度分离）。
        # mastery_state: learning/consolidating/long_term/relearning
        # mastery_src:   fsrs(新状态机写入) / legacy(历史 mastered=1 回填，诚实标注)
        # 回填不改变现有队列行为：mastered=1 的词 → long_term；其余 → learning。
        rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(review_state)").fetchall()}
        if "mastery_state" not in rcols:
            self._conn.execute("ALTER TABLE review_state ADD COLUMN mastery_state TEXT DEFAULT 'learning'")
            self._conn.execute("ALTER TABLE review_state ADD COLUMN mastery_src TEXT DEFAULT ''")
            self._conn.execute("UPDATE review_state SET mastery_state='long_term', mastery_src='legacy' WHERE mastered=1")
            self._conn.execute("UPDATE review_state SET mastery_src='fsrs' WHERE mastery_state='learning' AND mastered=0 AND reps>0")
        rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(review_state)").fetchall()}
        if "mastery_lapses" not in rcols:
            self._conn.execute("ALTER TABLE review_state ADD COLUMN mastery_lapses INTEGER DEFAULT 0")
            # 老数据把当前 lapses 作为本轮 durable 起点，不再永久卡死 lapses>0 的词
            self._conn.execute("UPDATE review_state SET mastery_lapses=COALESCE(lapses,0)")
                # review_state 迁移：老库无 collected 列 → 补列；仅首次迁移时把「收藏但未学过」的词回填为已收藏
        rcols = {r[1] for r in self._conn.execute("PRAGMA table_info(review_state)").fetchall()}
        if "collected" not in rcols:
            self._conn.execute("ALTER TABLE review_state ADD COLUMN collected INTEGER DEFAULT 0")
            self._conn.execute("UPDATE review_state SET collected=1 WHERE n=0 AND interval_days=0")
        # WP7 语法间隔复习：additive 列（旧记录保持 due_date=''，按未到期/未安排处理）
        _gcols = {r[1] for r in self._conn.execute("PRAGMA table_info(grammar_seen)").fetchall()}
        if "due_date" not in _gcols:
            self._conn.execute("ALTER TABLE grammar_seen ADD COLUMN due_date TEXT DEFAULT ''")
        if "interval_days" not in _gcols:
            self._conn.execute("ALTER TABLE grammar_seen ADD COLUMN interval_days INTEGER DEFAULT 0")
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
        # session_answers 迁移: 老库无 answered_at(答题时刻) → 补列。
        # 之前「今天背了哪些词」按会话开始日归属，跨天续学/跨午夜学习会把答题记到错误的日期。
        _acols = {r[1] for r in self._conn.execute("PRAGMA table_info(session_answers)").fetchall()}
        if "answered_at" not in _acols:
            self._conn.execute("ALTER TABLE session_answers ADD COLUMN answered_at TEXT DEFAULT ''")
        # 迁移：正式 FSRS 复习与强化练习分轨（2026-11 审计）
        _acols = {r[1] for r in self._conn.execute("PRAGMA table_info(session_answers)").fetchall()}
        for _acol, _addl in (
            ("event_type", "TEXT DEFAULT 'legacy'"),
            ("is_formal", "INTEGER DEFAULT 1"),
            ("modality", "TEXT DEFAULT 'recall'"),
        ):
            if _acol not in _acols:
                self._conn.execute(f"ALTER TABLE session_answers ADD COLUMN {_acol} {_addl}")
        _pincols = {r[1] for r in self._conn.execute("PRAGMA table_info(learning_pins)").fetchall()}
        if _pincols and "new_word" not in _pincols:
            self._conn.execute("ALTER TABLE learning_pins ADD COLUMN new_word INTEGER DEFAULT 0")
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
            # D-01：禁止静默清空学习数据。默认直接阻塞启动并给出明确提示；
            # 只有显式设置 VOCAFLASH_ALLOW_DECK_REBUILD=1 才允许重建，且重建前强制备份。
            if os.environ.get("VOCAFLASH_ALLOW_DECK_REBUILD") != "1":
                raise RuntimeError(
                    "词库词数与数据库不一致，已阻止自动重建以避免清空学习记录。"
                    "请备份后设置环境变量 VOCAFLASH_ALLOW_DECK_REBUILD=1 再启动，"
                    "或修复词库数据文件使其词数恢复一致。")
            backup_path = self.backup_database(self.db_path, tag="pre_rebuild")
            if not backup_path:
                raise RuntimeError("重建前备份失败，已中止重建。")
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

    def backup_database(self, db_path: str | None = None, tag: str = "auto") -> str:
        """D-05：用 SQLite backup API 做一致性备份，校验后保留最近 5 份。"""
        src = str(db_path or getattr(self, "db_path", ""))
        if not src or src == ":memory:" or not os.path.exists(src):
            return ""
        try:
            if os.path.getsize(src) < 200_000:
                return ""
            bdir = Path(src).parent / "backups"
            bdir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            dst = bdir / f"vocabflash_{tag}_{ts}.db"
            tmp = dst.with_suffix(".db.tmp")
            sconn = sqlite3.connect(src)
            dconn = sqlite3.connect(str(tmp))
            try:
                sconn.backup(dconn)
                chk = dconn.execute("PRAGMA quick_check").fetchone()
            finally:
                dconn.close(); sconn.close()
            if not chk or chk[0] != "ok":
                tmp.unlink(missing_ok=True)
                return ""
            tmp.replace(dst)
            olds = sorted(bdir.glob(f"vocabflash_{tag}_*.db"), key=lambda x: x.stat().st_mtime, reverse=True)
            for old in olds[5:]:
                try: old.unlink()
                except OSError: pass
            return str(dst)
        except Exception:
            return ""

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

    def _not_blocked_cond(self, alias: str = "w") -> str:
        """只排除黑名单词（长度/格式/缩写交由 eligibility 统一判定）。

        为什么分开：`_blocked_cond` 里的 `LENGTH >= 4` 是字符长度（连字符也算），
        与 eligibility 的「字母数 >= 3」不是一个口径，会导致池统计与取词不一致。
        新词池、池统计统一走本条件 + Python 精筛。
        """
        items = ",".join("'%s'" % w for w in BLOCKED_WORDS)
        return " AND LOWER(%s.word) NOT IN (%s)" % (alias, items)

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

    def _learn_or_pinned_cond(self, deck_id: int, alias: str = "w") -> str:
        """复习侧条件：正常学习池 OR 搜索加入 pin（状态 pending/active）。"""
        base = self._learn_cond(deck_id, alias)
        if not flags.enabled("search_pin", True):
            return base
        pin = ("LOWER(%s.word) IN (SELECT word_key FROM learning_pins"
               " WHERE state IN ('pending','active'))" % alias)
        core = base.strip()
        if core.upper().startswith("AND "):
            core = core[3:].strip()
        if core:
            return " AND ((%s) OR %s)" % (core, pin)
        return base

    def _cross_deck_learned_cond(self, deck_id: int, alias: str = "w") -> str:
        """历史跨词库去重条件（已停用，保留仅供旧查询兼容）。

        2026-12 修复：新词按「本词库无 review_state」判定，不再因为别的词库学过
        而吞掉本词库新词（否则中考剩 69 个未学词只安排 17 个新词）。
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
        """背单词池大小（学习侧实际可取的词数）：与取词共用 eligibility 规则。

        浏览/搜索是全量，学习池按核心层收敛（2026-09 用户拍板: 背单词只背核心词）。
        """
        rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w WHERE w.deck_id=?"
            + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id,))
        return sum(1 for (w, f) in rows if eligibility.is_eligible(w, f))

    def pool_learned_count(self, deck_id: int) -> int:
        """背单词池内「已学」词数（与 pool_count 同过滤 + 有复习记录）。

        进度 = pool_learned_count / pool_count —— 学习侧唯一正确口径。
        """
        rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w JOIN review_state r ON r.word_id=w.id"
            " WHERE w.deck_id=?" + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id,))
        return sum(1 for (w, f) in rows if eligibility.is_eligible(w, f))

    def pool_breakdown(self, deck_id: int) -> dict:
        """池数量可解释（任务 3.2）：原始 / 候选 / 排除原因 / 有效池 / 已首学 / 待首学。

        不变量：pool = learned + cross_deck_learned + new_remaining
        （cross_deck_learned = 池内合法但已在别的词库学过：计入已覆盖，不算新词）
        """
        total = self._query("SELECT COUNT(*) FROM words WHERE deck_id=?", (deck_id,))[0][0]
        cand_rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w WHERE w.deck_id=?"
            + self._not_blocked_cond("w") + self._learn_cond(deck_id, "w"),
            (deck_id,))
        reasons = {"empty": 0, "too_short": 0, "short_low_freq": 0,
                   "invalid_format": 0, "all_caps_acronym": 0}
        pool = 0
        for row in cand_rows:
            w = row[0]
            ok, reason = eligibility.classify(w, row[1] if len(row) > 1 else 0)
            if ok:
                pool += 1
            else:
                reasons[reason] = reasons.get(reason, 0) + 1
        learned_rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w"
            " JOIN review_state r ON r.word_id=w.id"
            " WHERE w.deck_id=?" + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w"),
            (deck_id,))
        learned = sum(1 for (w, f) in learned_rows if eligibility.is_eligible(w, f))
        remaining = self.new_word_count(deck_id)
        cross = self.cross_deck_learned_count(deck_id)
        return {
            "deck_total": total,
            "candidate": pool,
            "excluded": reasons,
            "pool": pool,
            "learned": learned,
            "cross_deck_learned": cross,
            "cross_deck_excluded": cross,
            "learned_covered": learned + cross,
            "pool_covered": learned + cross,
            "new_remaining": remaining,
            "new_available": remaining,
        }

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

    @staticmethod
    def _like_escape(q: str) -> str:
        r"""F/B1：LIKE 参数转义，%、_、\ 按字面匹配。"""
        return (q or "").replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def search_words_page(self, deck_key: str, q: str, limit: int = 60,
                          offset: int = 0) -> tuple[list[dict], int]:
        """词库搜索（B1-B4/B8）：转义通配符、排序、跨 deck 去重后再分页。

        - 精确（忽略大小写）→ 前缀 → 词中 → 释义/音标；
        - 同词优先当前 deck，其次 deck_id 小的；小写词条排在首字母大写词条前；
        - 查询为词形/空格变体时用 word_lookup 解析词头（studies→study, e mail→e-mail）。
        """
        q = (q or "").strip()
        if not q:
            return [], 0
        active = self._deck_id(deck_key)
        esc = self._like_escape(q)
        like = f"%{esc}%"
        prefix = f"{esc}%"
        rows = self._query(
            "SELECT id, word, phonetic, meaning, example, example_cn, example_video,"
            " mnemonic, deck_id FROM words"
            " WHERE word LIKE ? ESCAPE '\\' OR meaning LIKE ? ESCAPE '\\'"
            " OR phonetic LIKE ? ESCAPE '\\'", (like, like, like))
        ql = q.lower()
        best: dict[str, tuple] = {}
        for r in rows:
            w = self._word_dict(r)
            head = (w.get("word") or "").strip()
            wl = head.lower()
            if head.lower() == ql:
                rank = 0
            elif head.lower().startswith(ql):
                rank = 1
            elif ql in wl:
                rank = 2
            else:
                rank = 3
            # 同名跨 deck：当前 deck 优先，其次 deck_id 小者
            dpri = (0 if active is not None and int(r[8] or 0) == active else 1,
                    int(r[8] or 0))
            key = wl
            if key not in best or (rank, dpri) < (best[key][0], best[key][1]):
                best[key] = (rank, dpri, w)
        out = []
        for wl, (rank, _dpri, w) in best.items():
            head = (w.get("word") or "").strip()
            proper = 1 if head[:1].isupper() else 0
            out.append((rank, proper, wl, w))
        # B4：词形/空格/连字符变体解析（只补一个词头，不改变原有匹配）
        resolved_word = None
        if re.fullmatch(r"[A-Za-z][A-Za-z' .-]*", q):
            cands = [q, q.replace(" ", "-"), q.replace("-", " "), q.replace(" ", "")]
            for cand in cands:
                if not cand or cand.lower() in best:
                    continue
                hit = self.word_lookup(cand)
                if hit and hit.get("in_library") and hit.get("word_id"):
                    rr = self._query(
                        "SELECT id, word, phonetic, meaning, example, example_cn,"
                        " example_video, mnemonic, deck_id FROM words WHERE id=? LIMIT 1",
                        (int(hit["word_id"]),))
                    if rr:
                        w = self._word_dict(rr[0])
                        resolved_word = w.get("word")
                        out.append((-1, 0, w["word"].lower(), w))
                        best[w["word"].lower()] = (0, (0, 0), w)
                        break
        out.sort(key=lambda x: (x[0], x[1], x[2]))
        total = len(out)
        words = [x[3] for x in out[max(0, offset):max(0, offset) + max(1, limit)]]
        return words, total

    def search_words(self, deck_key: str, q: str) -> list[dict]:
        """兼容旧调用：返回第一页 60 条（全词库，B1-B4 规则）。"""
        words, _ = self.search_words_page(deck_key, q, limit=60, offset=0)
        return words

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
                " w.exam_freq, COALESCE(w.image_url, '') FROM words w WHERE LOWER(w.word)=?"
                " ORDER BY w.exam_freq DESC, w.deck_id LIMIT 1", (cand,))
            if rows:
                r = rows[0]
                return {"word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
                        "example": r[4] or "", "example_cn": r[5] or "",
                        "exam_freq": r[6] or 0, "in_library": True, "word_id": r[0],
                        "image_url": r[7] or ""}
            return None

        info = _hit(w)
        if info is None:
            # 词形还原：统一 Resolver（仅屈折，词库验证），再取候选查库
            import os
            lib = self._library_word_set()
            if os.environ.get("VOCAFLASH_LEGACY_EXTRACT") == "1":
                from .core.word_legacy import lemmatize_candidates
                cands = lemmatize_candidates(w, lib)
            else:
                from .core.word_pipeline import Resolver
                r = Resolver(lib).resolve(w)
                cands = [r.lemma, *r.alts] if r.how != "oov" else []
            for cand in cands:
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

    def collect_word(self, word: str, sentence: str = "", source: str = "",
                     auto: bool = False) -> dict:
        """收藏生词：词库内→进生词本/学习队列；词库外→进 vocab_notes。

        F3：搜索队列关闭时退化为纯生词本（notebook-only pin），不再假成功；
        F6：基础功能词/不合法词直接拒绝并带 reason；
        U1/F9：错题自动收录（auto=True）只进生词本，不占学习队列。
        """
        w = (word or "").strip()
        if not w:
            raise ValueError("单词为空")
        if w.lower() in BLOCKED_WORDS:
            return {"word": w, "in_library": True, "collected": False,
                    "reason": "该词不在学习范围（基础功能词）", "code": "blocked",
                    "status": "该词不在学习范围（基础功能词）"}
        lookup = self.word_lookup(w)
        if lookup and lookup.get("in_library"):
            target = self._resolve_pin_word(lookup.get("word") or w)
            if not target:
                return {"word": lookup.get("word") or w, "in_library": True,
                        "collected": False, "reason": "词库中未找到该单词",
                        "code": "not_found", "status": "词库中未找到该单词"}
            lw = (target.get("word") or "").strip().lower()
            if lw in BLOCKED_WORDS:
                return {"word": target["word"], "in_library": True, "collected": False,
                        "reason": "该词不在学习范围（基础功能词）", "code": "blocked",
                        "status": "该词不在学习范围（基础功能词）"}
            ok, code = eligibility.classify(target["word"], target.get("exam_freq") or 0)
            if not ok:
                reason = "该词不在学习范围（缩写/专有名词/过短词）"
                return {"word": target["word"], "in_library": True, "collected": False,
                        "reason": reason, "code": code, "status": reason}
            wid = target["id"]
            rs = self.get_review_state(wid)
            if self._rs_has_state(rs):
                if (rs or {}).get("collected"):
                    return {"word": target["word"], "in_library": True,
                            "collected": False, "already": True, "code": "exists",
                            "status": "已在生词本/复习中"}
                self.mark_collected(wid, source)
                return {"word": target["word"], "in_library": True, "collected": True,
                        "code": "added", "status": "已加入生词本（保留原复习进度）"}
            if auto:
                nb = self._pin_notebook_only(lw, target)
                if nb.get("status") == "rejected":
                    return {"word": target["word"], "in_library": True,
                            "collected": False, "reason": nb.get("reason", "加入失败"),
                            "code": nb.get("code", "rejected"), "status": nb.get("reason", "加入失败")}
                return {"word": target["word"], "in_library": True, "collected": True,
                        "pin_id": nb.get("pin_id"), "pin_status": nb.get("status"),
                        "code": "added_notebook", "status": "已加入生词本"}
            if not flags.enabled("search_pin", True):
                pin = self._pin_notebook_only(lw, target)
                if pin.get("status") == "rejected":
                    return {"word": target["word"], "in_library": True,
                            "collected": False, "reason": pin.get("reason", "加入失败"),
                            "code": pin.get("code", "rejected"), "status": pin.get("reason", "加入失败")}
                return {"word": target["word"], "in_library": True, "collected": True,
                        "pin_id": pin.get("pin_id"), "pin_status": pin.get("status"),
                        "code": "added_notebook",
                        "status": "已加入生词本（学习队列已关闭）"}
            pin = self.pin_word(word_id=wid, word=target["word"], source="collect", collected=1)
            if pin.get("status") == "exists" and pin.get("already"):
                return {"word": target["word"], "in_library": True, "collected": False,
                        "already": True, "pin_id": pin.get("pin_id"), "code": "exists",
                        "status": "已在生词本/标准学习队列中"}
            if pin.get("status") == "rejected":
                if pin.get("code") == "queue_full":
                    nb = self._pin_notebook_only(lw, target)
                    return {"word": target["word"], "in_library": True,
                            "collected": True, "pin_id": nb.get("pin_id"),
                            "code": "added_notebook",
                            "status": "已加入生词本（待学队列已满，未加入队列）"}
                reason = pin.get("reason") or "无法加入学习队列"
                return {"word": target["word"], "in_library": True, "collected": False,
                        "reason": reason, "code": pin.get("code", "rejected"), "status": reason}
            return {"word": target["word"], "in_library": True, "collected": True,
                    "pin_id": pin.get("pin_id"), "pin_status": pin.get("status"),
                    "code": "added",
                    "status": "已加入生词本与标准学习队列"}
        # 词库外 → vocab_notes upsert（统一小写键，避免 Apple/apple 两条）
        note = w.lower()
        with self._lock:
            self._conn.execute(
                "INSERT INTO vocab_notes(word, phonetic, meaning, example, context_sentence, source_desc)"
                " VALUES(?,?,?,?,?,?)"
                " ON CONFLICT(word) DO UPDATE SET context_sentence=excluded.context_sentence,"
                " source_desc=excluded.source_desc",
                (note, (lookup or {}).get("phonetic", "") or "",
                 (lookup or {}).get("meaning", "") or "",
                 (lookup or {}).get("example", "") or "",
                 (sentence or "").strip(), (source or "").strip()))
            self._conn.commit()
        return {"word": note, "in_library": False, "collected": True,
                "status": "已加入生词本（超纲词，自动记录原句）"}

    def release_word(self, word_id: int) -> bool:
        """生词本退出（V2.1）：达到长期掌握后自动移出顽固词队列，保留历史答题记录。"""
        cur = self._exec(
            "UPDATE review_state SET collected=0 WHERE word_id=? AND collected=1", (word_id,))
        return cur.rowcount > 0

    @staticmethod
    def _rs_has_state(rs) -> bool:
        """真实学习状态：空壳(limbo) reps=n=interval=0 不算已学。"""
        if not rs:
            return False
        return (int(rs.get("reps") or 0) > 0
                or int(rs.get("n") or 0) > 0
                or int(rs.get("interval_days") or 0) > 0)

    def _resolve_pin_word(self, word_key: str) -> Optional[dict]:
        """按 headword 解析 pin 目标词条。

        F1：已有真实学习状态的行优先（最低 deck_id，同跨库复习归属规则）；
        没有任何真实状态时才按 专升本 → 四级 → 中考 → 其它 的偏好。
        limbo 空壳不算真实状态（F4）。
        """
        key = (word_key or "").strip().lower()
        if not key:
            return None
        base_sql = (
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, w.exam_freq, w.deck_id, d.key"
            " FROM words w JOIN decks d ON d.id=w.deck_id"
            " LEFT JOIN review_state r ON r.word_id=w.id"
            " WHERE LOWER(w.word)=?")
        real_cond = (" AND (COALESCE(r.reps,0)>0 OR COALESCE(r.n,0)>0"
                     " OR COALESCE(r.interval_days,0)>0)")
        rows = self._query(base_sql + real_cond + " ORDER BY w.deck_id ASC, w.id LIMIT 1", (key,))
        if not rows:
            rows = self._query(
                base_sql + " ORDER BY CASE d.key WHEN 'zhuanshengben' THEN 0"
                " WHEN 'cet4' THEN 1 WHEN 'zhongkao' THEN 2 ELSE 3 END, w.id LIMIT 1",
                (key,))
        if not rows:
            return None
        r = rows[0]
        d = self._word_dict(r[:8])
        d.update({"exam_freq": int(r[8] or 0), "deck_id": int(r[9] or 0), "deck_key": r[10] or ""})
        return d

    def _pin_word_state(self, word_id: int) -> str:
        rs = self.get_review_state(word_id)
        if not rs or not self._rs_has_state(rs):
            return "new"
        return "mastered" if int(rs.get("mastered") or 0) else "learned"

    def pinned_word_info(self) -> dict[int, dict]:
        """当前 pending/active pins 的解析后 word_id → 元数据（用于会话标记）。

        v4 起改为批量解析（2 条 SQL 替代每条 pin 2 条 SQL）：125 条 pin 时从约
        1.9s 降到几十毫秒，避免首页预览/开课时被 pin 解析拖住。
        """
        if not flags.enabled("search_pin", True):
            return {}
        rows = self._query(
            "SELECT id, word_key, state FROM learning_pins"
            " WHERE state IN ('pending','active') ORDER BY id ASC")
        if not rows:
            return {}
        keys = sorted({(wk or "").strip().lower() for _, wk, _ in rows if (wk or "").strip()})
        if not keys:
            return {}
        ph = ",".join("?" * len(keys))
        sql = (
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, w.exam_freq, w.deck_id, d.key,"
            " COALESCE(r.reps,0), COALESCE(r.n,0), COALESCE(r.interval_days,0)"
            " FROM words w JOIN decks d ON d.id=w.deck_id"
            " LEFT JOIN review_state r ON r.word_id=w.id"
            " WHERE LOWER(w.word) IN (" + ph + ")")
        pref = {"zhuanshengben": 0, "cet4": 1, "zhongkao": 2}
        best: dict[str, tuple] = {}
        best_row: dict[str, tuple] = {}
        for r in self._query(sql, tuple(keys)):
            kw = (r[1] or "").strip().lower()
            real = (int(r[11] or 0) > 0 or int(r[12] or 0) > 0 or int(r[13] or 0) > 0)
            deck_id = int(r[9] or 0)
            rank = (0 if real else 1,
                    deck_id if real else pref.get(r[10] or "", 3),
                    int(r[0]))
            if kw not in best or rank < best[kw]:
                best[kw] = rank
                best_row[kw] = (r, real)
        out: dict[int, dict] = {}
        for pid, wk, state in rows:
            key = (wk or "").strip().lower()
            item = best_row.get(key)
            if not item:
                continue
            r, real = item
            d = self._word_dict(r[:8])
            d.update({"exam_freq": int(r[8] or 0), "deck_id": int(r[9] or 0),
                      "deck_key": r[10] or ""})
            out[int(d["id"])] = {"pin_id": int(pid), "state": state, "new": not real}
        return out

    def _pin_notebook_only(self, word_key: str, target: Optional[dict] = None) -> dict:
        """只进生词本、不进学习队列（flag 关闭时的收藏兜底 / 纯生词本项）。"""
        wk = (word_key or "").strip().lower()
        target = target or self._resolve_pin_word(wk)
        if not target:
            return {"status": "rejected", "reason": "词库中未找到该单词", "code": "not_found"}
        now = datetime.now().isoformat(timespec="seconds")
        rows = self._query(
            "SELECT id, state, collected FROM learning_pins WHERE word_key=?", (wk,))
        if rows:
            pid, state, col = int(rows[0][0]), rows[0][1], int(rows[0][2] or 0)
            self._execute(
                "UPDATE learning_pins SET collected=1, word_id=?, updated_at=? WHERE id=?",
                (target["id"], now, pid))
            self._commit()
            return {"status": "exists", "already": bool(col), "pin_id": pid,
                    "word": target["word"], "word_id": target["id"],
                    "deck_key": target["deck_key"],
                    "word_state": self._pin_word_state(target["id"])}
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO learning_pins(word_key, word_id, source, collected, new_word,"
                " state, created_at, updated_at) VALUES(?,?,?,?,0,'released',?,?)",
                (wk, target["id"], "notebook", 1, now, now))
            self._conn.commit()
            pid = int(cur.lastrowid or 0)
        return {"status": "created", "already": False, "pin_id": pid,
                "word": target["word"], "word_id": target["id"],
                "deck_key": target["deck_key"],
                "word_state": self._pin_word_state(target["id"])}

    def pin_word(self, word_id: int = 0, word: str = "", source: str = "search",
                 collected: int = 0) -> dict:
        """把查词点击的单词加入标准学习队列（幂等；不创建 review_state）。"""
        if not flags.enabled("search_pin", True):
            return {"status": "rejected", "reason": "搜索加入功能已关闭",
                    "code": "flag_off"}
        word_key = ""
        if word_id:
            rows = self._query("SELECT LOWER(word) FROM words WHERE id=?", (int(word_id),))
            if rows:
                word_key = rows[0][0] or ""
        if not word_key and word:
            word_key = str(word).strip().lower()
        if not word_key:
            return {"status": "rejected", "reason": "单词不存在", "code": "not_found"}
        if source not in ("search", "collect"):
            return {"status": "rejected", "reason": "不支持的加入来源",
                    "code": "invalid_source"}
        if word_key in BLOCKED_WORDS:
            return {"status": "rejected", "reason": "该词不在学习范围（基础功能词）",
                    "code": "blocked"}
        target = self._resolve_pin_word(word_key)
        if not target:
            return {"status": "rejected", "reason": "词库中未找到该单词", "code": "not_found"}
        ok, code = eligibility.classify(target["word"], target.get("exam_freq") or 0)
        if not ok:
            return {"status": "rejected", "reason": "该词不在学习范围（缩写/专有名词/过短词）",
                    "code": code}
        needs_new = not self._rs_has_state(self.get_review_state(target["id"]))
        now = datetime.now().isoformat(timespec="seconds")
        rows = self._query(
            "SELECT id, state, collected, source, new_word FROM learning_pins WHERE word_key=?",
            (word_key,))
        if rows:
            pid, state = int(rows[0][0]), rows[0][1]
            col, old_src, old_nw = int(rows[0][2] or 0), rows[0][3] or "", int(rows[0][4] or 0)
            if state == "released":
                self._execute(
                    "UPDATE learning_pins SET state='pending', word_id=?, source=?,"
                    " collected=?, new_word=?, created_at=?, updated_at=?, released_at=''"
                    " WHERE id=?",
                    (target["id"], source or "search", 1 if (collected or col) else 0,
                     1 if needs_new else 0, now, now, pid))
                self._commit()
                return {"status": "created", "already": False, "pin_id": pid,
                        "word": target["word"], "word_id": target["id"],
                        "deck_key": target["deck_key"],
                        "word_state": self._pin_word_state(target["id"])}
            # 旧 limbo 迁移来的 legacy_collect：被重新搜索/收藏时提升优先级
            new_src = old_src
            if state == "pending":
                if (source or "search") == "search" and old_src != "search":
                    new_src = "search"
                elif source == "collect" and old_src not in ("search", "collect"):
                    new_src = "collect"
            new_nw = (1 if needs_new else 0) if state == "pending" else old_nw
            if (collected and not col) or new_src != old_src or new_nw != old_nw:
                self._execute(
                    "UPDATE learning_pins SET collected=?, source=?, word_id=?, new_word=?,"
                    " updated_at=? WHERE id=?",
                    (1 if (collected or col) else 0, new_src, target["id"], new_nw, now, pid))
                self._commit()
            return {"status": "exists", "already": True, "pin_id": pid,
                    "word": target["word"], "word_id": target["id"],
                    "deck_key": target["deck_key"],
                    "word_state": self._pin_word_state(target["id"])}
        n_pending = self._query(
            "SELECT COUNT(*) FROM learning_pins WHERE state='pending'"
            " AND source IN ('search','collect')")[0][0]
        if n_pending >= 50:
            return {"status": "rejected",
                    "reason": "待学队列已满（50 个），先完成标准学习再添加",
                    "code": "queue_full"}
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO learning_pins(word_key, word_id, source, collected, new_word,"
                " state, created_at, updated_at) VALUES(?,?,?,?,?, 'pending', ?, ?)",
                (word_key, target["id"], source or "search", 1 if collected else 0,
                 1 if needs_new else 0, now, now))
            self._conn.commit()
            pid = int(cur.lastrowid or 0)
        return {"status": "created", "already": False, "pin_id": pid,
                "word": target["word"], "word_id": target["id"],
                "deck_key": target["deck_key"],
                "word_state": self._pin_word_state(target["id"])}

    def unpin(self, pin_id: int) -> bool:
        """移出学习队列：只改队列状态，保留生词本收录（U2/F5）。"""
        now = datetime.now().isoformat(timespec="seconds")
        cur = self._exec(
            "UPDATE learning_pins SET state='released', updated_at=?, released_at=?"
            " WHERE id=? AND state != 'released'", (now, now, int(pin_id)))
        self._commit()
        return cur.rowcount > 0

    def unpin_word(self, word_key: str) -> bool:
        now = datetime.now().isoformat(timespec="seconds")
        cur = self._exec(
            "UPDATE learning_pins SET state='released', updated_at=?, released_at=?"
            " WHERE word_key=? AND state != 'released'",
            (now, now, (word_key or "").strip().lower()))
        self._commit()
        return cur.rowcount > 0

    def list_pins(self) -> list[dict]:
        rows = self._query(
            "SELECT id, word_key, state, source, collected, created_at, updated_at"
            " FROM learning_pins WHERE state IN ('pending','active')"
            " ORDER BY CASE state WHEN 'pending' THEN 0 ELSE 1 END,"
            " CASE WHEN state='pending' AND source='search' THEN 0"
            " WHEN state='pending' AND source='collect' THEN 1"
            " WHEN state='pending' THEN 2 ELSE 3 END, id ASC")
        out = []
        for pid, wk, state, source, collected, created, updated in rows:
            target = self._resolve_pin_word(wk)
            if not target:
                continue
            rs = self.get_review_state(target["id"]) or {}
            out.append({"pin_id": int(pid), "word": target["word"], "word_id": target["id"],
                        "word_key": wk, "state": state, "source": source or "search",
                        "collected": bool(collected), "deck_key": target["deck_key"],
                        "word_state": self._pin_word_state(target["id"]),
                        "due_date": rs.get("due_date", ""),
                        "created_at": created or "", "updated_at": updated or ""})
        return out

    def pinned_cards(self, today: str, limit: int = 3, exclude_ids=None,
                     exclude_words=None) -> list[dict]:
        """标准学习可注入的 pin 卡：未服务(pending)优先，其次到期(active)卡。"""
        if not flags.enabled("search_pin", True):
            return []
        lim = max(1, int(limit))
        rows = self._query(
            "SELECT id, word_key, state FROM learning_pins"
            " WHERE state IN ('pending','active')"
            " ORDER BY CASE state WHEN 'pending' THEN 0 ELSE 1 END,"
            " CASE WHEN state='pending' AND source='search' THEN 0"
            " WHEN state='pending' AND source='collect' THEN 1"
            " WHEN state='pending' THEN 2 ELSE 3 END, id ASC")
        ex_ids = {int(i) for i in (exclude_ids or [])}
        ex_words = {(w or "").strip().lower() for w in (exclude_words or [])}
        out: list[dict] = []
        for pid, wk, state in rows:
            if len(out) >= lim:
                break
            target = self._resolve_pin_word(wk)
            if not target:
                continue
            if target["id"] in ex_ids or (target["word"] or "").strip().lower() in ex_words:
                continue
            if not eligibility.is_eligible(target["word"], target.get("exam_freq") or 0):
                continue
            rs = self.get_review_state(target["id"])
            if state == "active":
                if not self._rs_has_state(rs):
                    continue
                if int((rs or {}).get("mastered") or 0):
                    continue
                if str((rs or {}).get("due_date") or "") > str(today or ""):
                    continue
                if not self._rs_has_state(rs):
                    continue
            d = dict(target)
            d["due_date"] = (rs or {}).get("due_date", "") or ""
            d["interval_days"] = (rs or {}).get("interval_days", 0) or 0
            d["_freq"] = int(target.get("exam_freq") or 0)
            d["_days"] = 0
            d["_risk"] = 1.0
            d["_deck_key"] = target.get("deck_key", "")
            d["_pin"] = True
            d["_pin_id"] = int(pid)
            d["_pin_state"] = state
            d["_pin_new"] = not self._rs_has_state(rs)
            out.append(d)
        return out

    def activate_pin(self, word_id: int, mastered: int = 0) -> None:
        """pin 卡被正式答过后：pending → active；长期掌握则 released。

        F1：按 headword (word_key) 匹配，避免用户先在别的词库学了这个词时
        pin 仍挂在旧 word_id 上永远不激活。
        """
        wk_rows = self._query("SELECT LOWER(word) FROM words WHERE id=?", (int(word_id),))
        if not wk_rows:
            return
        wk = wk_rows[0][0] or ""
        if not wk:
            return
        rows = self._query(
            "SELECT id FROM learning_pins WHERE word_key=? AND state IN ('pending','active')",
            (wk,))
        if not rows:
            return
        target = self._resolve_pin_word(wk)
        wid = target["id"] if target else int(word_id)
        now = datetime.now().isoformat(timespec="seconds")
        for (pid,) in rows:
            state = "released" if mastered else "active"
            self._execute(
                "UPDATE learning_pins SET state=?, word_id=?, updated_at=?,"
                " released_at=CASE WHEN ?='released' THEN ? ELSE '' END WHERE id=?",
                (state, wid, now, state, now, int(pid)))
        self._commit()

    def card_is_pin(self, session_id: int, word_id: int) -> bool:
        rows = self._query(
            "SELECT 1 FROM session_cards WHERE session_id=? AND word_id=?"
            " AND COALESCE(reason,'') LIKE '%SEARCH_PIN%' LIMIT 1",
            (session_id, int(word_id)))
        return bool(rows)

    def collect_word_by_id(self, word_id: int, source: str = "",
                           auto: bool = False) -> dict:
        """按 word_id 收藏生词（自动收录用）：词库内标记 collected，保留 SM-2 进度。"""
        w = (self.get_word_by_id(word_id) or {}).get("word", "")
        if not w:
            return {"word": "", "collected": False, "status": "单词不存在",
                    "reason": "单词不存在", "code": "not_found"}
        target = self._resolve_pin_word(w) or {"id": int(word_id), "word": w,
                                               "deck_key": "", "exam_freq": 0}
        lw = (target.get("word") or w).strip().lower()
        if lw in BLOCKED_WORDS:
            return {"word": w, "collected": False, "code": "blocked",
                    "reason": "该词不在学习范围（基础功能词）",
                    "status": "该词不在学习范围（基础功能词）"}
        ok, code = eligibility.classify(target.get("word") or w, target.get("exam_freq") or 0)
        if not ok:
            reason = "该词不在学习范围（缩写/专有名词/过短词）"
            return {"word": w, "collected": False, "code": code,
                    "reason": reason, "status": reason}
        wid = int(target["id"])
        rs = self.get_review_state(wid)
        if self._rs_has_state(rs):
            if (rs or {}).get("collected"):
                return {"word": w, "collected": False, "already": True,
                        "code": "exists", "status": "已在生词本/复习中"}
            self.mark_collected(wid, source)
            return {"word": w, "collected": True, "code": "added",
                    "status": "已加入生词本"}
        if auto:
            nb = self._pin_notebook_only(lw, target)
            if nb.get("status") == "rejected":
                return {"word": w, "collected": False, "code": nb.get("code", "rejected"),
                        "reason": nb.get("reason", "加入失败"),
                        "status": nb.get("reason", "加入失败")}
            return {"word": w, "collected": True, "pin_id": nb.get("pin_id"),
                    "code": "added_notebook", "status": "已加入生词本"}
        if not flags.enabled("search_pin", True):
            nb = self._pin_notebook_only(lw, target)
            if nb.get("status") == "rejected":
                return {"word": w, "collected": False, "code": nb.get("code", "rejected"),
                        "reason": nb.get("reason", "加入失败"),
                        "status": nb.get("reason", "加入失败")}
            return {"word": w, "collected": True, "pin_id": nb.get("pin_id"),
                    "code": "added_notebook", "status": "已加入生词本（学习队列已关闭）"}
        pin = self.pin_word(word_id=wid, word=target.get("word") or w,
                            source="collect", collected=1)
        if pin.get("status") == "rejected":
            if pin.get("code") == "queue_full":
                nb = self._pin_notebook_only(lw, target)
                return {"word": w, "collected": True, "pin_id": nb.get("pin_id"),
                        "code": "added_notebook",
                        "status": "已加入生词本（待学队列已满，未加入队列）"}
            reason = pin.get("reason") or "加入失败"
            return {"word": w, "collected": False, "code": pin.get("code", "rejected"),
                    "reason": reason, "status": reason}
        return {"word": w, "collected": True, "pin_id": pin.get("pin_id"),
                "code": "added", "status": "已加入生词本与标准学习队列"}

    def is_notebook_word(self, word: str) -> bool:
        """是否在生词本（review_state.collected / pin.collected / vocab_notes）。"""
        w = (word or "").strip().lower()
        if not w:
            return False
        if self._query(
                "SELECT 1 FROM review_state r JOIN words w ON w.id=r.word_id"
                " WHERE r.collected=1 AND LOWER(w.word)=? LIMIT 1", (w,)):
            return True
        if self._query(
                "SELECT 1 FROM learning_pins WHERE collected=1 AND word_key=? LIMIT 1", (w,)):
            return True
        if self._query("SELECT 1 FROM vocab_notes WHERE LOWER(word)=? LIMIT 1", (w,)):
            return True
        return False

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
        like = (f"%{self._like_escape(q)}%" if q else "%")
        items: dict[str, dict] = {}
        # ① 词库内：已在复习队列的词
        rows = self._query(
            "SELECT w.word, w.phonetic, w.meaning, w.example, w.example_cn, w.mnemonic,"
            " w.exam_freq, r.mastered, r.due_date FROM review_state r"
            " JOIN words w ON w.id=r.word_id"
            " WHERE r.collected=1 AND (LOWER(w.word) LIKE ? ESCAPE '\\'"
            " OR COALESCE(w.meaning,'') LIKE ? ESCAPE '\\'"
            " OR COALESCE(w.phonetic,'') LIKE ? ESCAPE '\\')",
            (like, like, like))
        for r in rows:
            items[r[0].lower()] = {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                                   "example": r[3] or "", "example_cn": r[4] or "",
                                   "mnemonic": r[5] or "", "exam_freq": r[6] or 0,
                                   "mastered": r[7] or 0, "due_date": r[8] or "",
                                   "in_library": True, "source": "复习队列"}
        # ①b 未学词以 pin 收藏（没有 review_state）；F5：移出队列不清生词本，
        # 所以只要 collected=1 就属于生词本，不受 state 限制。
        rows = self._query(
            "SELECT w.word, w.phonetic, w.meaning, w.example, w.example_cn, w.mnemonic,"
            " w.exam_freq, p.id, p.state FROM learning_pins p JOIN words w ON w.id=p.word_id"
            " WHERE p.collected=1"
            " AND (LOWER(w.word) LIKE ? ESCAPE '\\'"
            " OR COALESCE(w.meaning,'') LIKE ? ESCAPE '\\'"
            " OR COALESCE(w.phonetic,'') LIKE ? ESCAPE '\\')",
            (like, like, like))
        for r in rows:
            key = r[0].lower()
            if key not in items:
                items[key] = {"word": r[0], "phonetic": r[1] or "", "meaning": r[2] or "",
                              "example": r[3] or "", "example_cn": r[4] or "",
                              "mnemonic": r[5] or "", "exam_freq": r[6] or 0,
                              "mastered": 0, "due_date": "", "in_library": True,
                              "source": "待学队列" if r[8] in ("pending", "active") else "生词本",
                              "pin_id": int(r[7])}
        # ② 词库外：vocab_notes
        rows = self._query(
            "SELECT word, phonetic, meaning, example, context_sentence, source_desc"
            " FROM vocab_notes WHERE LOWER(word) LIKE ? ESCAPE '\\'"
            " OR COALESCE(meaning,'') LIKE ? ESCAPE '\\' OR COALESCE(phonetic,'') LIKE ? ESCAPE '\\'",
            (like, like, like))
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
        # F7：pin-only 的生词本词也进拼写训练池（没有 review_state 的按新词字段）
        pin_rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.mnemonic, w.exam_freq, COALESCE(r.mastered,0), COALESCE(r.due_date,''),"
            " COALESCE(r.lapses,0), COALESCE(r.consecutive_wrong,0),"
            " COALESCE(r.stability,0), COALESCE(r.reps,0), COALESCE(r.last_review,'')"
            " FROM learning_pins p JOIN words w ON w.id=p.word_id"
            " LEFT JOIN review_state r ON r.word_id=w.id"
            " WHERE p.collected=1"
            + self._blocked_cond("w"))
        rows = list(rows) + list(pin_rows)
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
            now = datetime.now().isoformat(timespec="seconds")
            c3 = self._conn.execute(
                "UPDATE learning_pins SET collected=0, updated_at=?,"
                " state=CASE WHEN state='pending' AND source IN ('collect','legacy_collect','auto')"
                " THEN 'released' ELSE state END"
                " WHERE word_key=? AND collected=1", (now, w))
            c2 = self._conn.execute("DELETE FROM vocab_notes WHERE LOWER(word)=?", (w,))
            self._conn.commit()
            return (c1.rowcount or 0) + (c2.rowcount or 0) + (c3.rowcount or 0) > 0

    def set_exam_freqs(self, freq_map: dict, reset: bool = False) -> None:
        """批量写入真题考频：freq_map: {lemma: count}。

        reset=True 先清零再写，用于按 lemma 重算后的全量刷新。
        """
        if not freq_map and not reset:
            return
        pairs = [(int(f), str(w).lower()) for w, f in (freq_map or {}).items()
                 if w and all(ch.isalpha() or ch in "-'" for ch in str(w))]
        with self._lock:
            if reset:
                self._conn.execute("UPDATE words SET exam_freq=0")
            if pairs:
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

    RETRY_GAP = 5   # 答错后至少隔 5 张其他卡再重学，避免「看答案→立刻重复」

    def requeue_card(self, session_id: int, word_id: int) -> None:
        """答错排入延迟重学队列：隔若干张后再出现，第二次错才真判遗忘。"""
        with self._lock:
            pos = self._conn.execute(
                "SELECT COALESCE(MAX(position),0)+1 FROM session_retry WHERE session_id=?",
                (session_id,)).fetchone()[0]
            answered = self._conn.execute(
                "SELECT COUNT(*) FROM session_answers WHERE session_id=?",
                (session_id,)).fetchone()[0]
            self._conn.execute(
                "INSERT INTO session_retry(session_id, word_id, is_new, position, ready_after)"
                " SELECT ?, word_id, is_new, ?, ? FROM session_cards"
                " WHERE session_id=? AND word_id=? LIMIT 1",
                (session_id, pos, int(answered) + 1 + self.RETRY_GAP, session_id, word_id))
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
            d = {"word_id": r[0], "is_new": r[1], "position": r[2], "in_retry": False}
            w = self._word_dict((r[0],) + r[3:9])
            d.update({k: w[k] for k in ("word", "phonetic", "meaning", "example",
                                        "example_cn", "example_video")})
            out.append(d)
        for r in rrows:
            d = {"word_id": r[0], "is_new": r[1], "position": r[2], "in_retry": True}
            w = self._word_dict((r[0],) + r[3:9])
            d.update({k: w[k] for k in ("word", "phonetic", "meaning", "example",
                                        "example_cn", "example_video")})
            out.append(d)
        out.sort(key=lambda x: x["position"])
        return out

    def unfinished_session(self, deck_id: int, today: str = "") -> Optional[int]:
        """最近一个「有答题记录」且未结束的会话 id（中途退出续学用）。

        只按 id 取最近会踩坑：用户点开学习页会产生一个空会话（0 答案），
        它会把上一轮真正有进度的会话顶掉，「继续上次」就变成了空壳。
        因此要求至少答过 1 题。

        today 非空时只认 **今天开始** 的会话：隔天的旧会话是过期快照
        （词可能已在别的会话学过、到期队列已变），续学只会重复背——
        这类会话由 StudyService 收尾结算，不再上屏。
        """
        sql = ("SELECT s.id FROM study_sessions s"
               " WHERE s.deck_id=? AND (s.ended_at IS NULL OR s.ended_at='')"
               " AND EXISTS (SELECT 1 FROM session_answers a WHERE a.session_id=s.id)")
        params: list = [deck_id]
        if today:
            sql += " AND date(s.started_at)=?"
            params.append(today)
        sql += " ORDER BY s.id DESC LIMIT 1"
        rows = self._query(sql, tuple(params))
        return rows[0][0] if rows else None

    def open_sessions(self, deck_id: int) -> list[int]:
        """该词库全部未结束会话 id（开新会话前统一收尾用）。"""
        rows = self._query(
            "SELECT id FROM study_sessions WHERE deck_id=? AND (ended_at IS NULL OR ended_at='')",
            (deck_id,))
        return [r[0] for r in rows]

    def extra_practice_ids_on(self, day: str) -> set[int]:
        """某天以「强化练习」身份答过的词 id。

        用途：昨日被拉来凑数的未到期词（event_type=extra_practice），今天按原
        到期日照样进队列，会形成「昨天刚背过、今天又出现」。开新会话时跳过这批词，
        等它们真正到期再复习（2026-12-01 用户反馈「一直出现」）。
        """
        rows = self._query(
            "SELECT DISTINCT word_id FROM session_answers"
            " WHERE date(COALESCE(NULLIF(answered_at,''),'')) = ?"
            " AND event_type = 'extra_practice'", (day,))
        return {r[0] for r in rows}

    def last_unfinished_cards(self, deck_id: int, before: str, limit: int = 50) -> list[int]:
        """上一次跨天会话里「没答过」的卡（昨日未完成），按原顺序返回。

        before: 今天日期（ISO）。只取 started_at 日期早于今天、且已结束的最近一条
        同词库会话，避免把今天中途退出的会话也算进来。
        用途：今日开新会话时把这些词排到最前，用户的昨日进度不会被新计划冲掉。
        """
        rows = self._query(
            "SELECT id FROM study_sessions WHERE deck_id=? AND started_at < ?"
            " AND ended_at IS NOT NULL AND ended_at<>'' ORDER BY id DESC LIMIT 1",
            (deck_id, before))
        if not rows:
            return []
        sid = rows[0][0]
        left = self._query(
            "SELECT word_id FROM session_cards WHERE session_id=?"
            " AND word_id NOT IN (SELECT word_id FROM session_answers WHERE session_id=?)"
            " ORDER BY position LIMIT ?", (sid, sid, limit))
        return [r[0] for r in left]

    def session_answer_dates(self, session_id: int) -> list[tuple]:
        """会话答题按日期分组：(date, total, correct, wrong, new)。

        归属日 = 答题时刻(answered_at)的日期，老数据无答题时刻则退回会话开始日。
        供 finish/收尾 把统计写进正确的那一天（跨午夜会话不再整段记到错误日期）。
        """
        return self._query(
            "SELECT date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) AS d,"
            " COUNT(*), SUM(CASE WHEN a.quality>=3 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN a.quality<3 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN a.is_new=1 THEN 1 ELSE 0 END)"
            " FROM session_answers a JOIN study_sessions s ON s.id=a.session_id"
            " WHERE a.session_id=? GROUP BY d", (session_id,))

    # ---------- 复习状态 ----------

    def get_review_state(self, word_id: int) -> Optional[dict]:
        rows = self._query(
            "SELECT word_id, n, interval_days, ease, due_date,"
            " consecutive_correct, consecutive_wrong, mastered, collected,"
            " stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses,"
            " mastery_state, mastery_src, COALESCE(mastery_lapses,0)"
            " FROM review_state WHERE word_id=?",
            (word_id,),
        )
        if not rows:
            return None
        row = rows[0]
        keys = ("word_id", "n", "interval_days", "ease", "due_date",
                "consecutive_correct", "consecutive_wrong", "mastered", "collected",
                "stability", "difficulty", "fsrs_state", "fsrs_step", "last_review", "reps", "lapses",
                "mastery_state", "mastery_src", "mastery_lapses")
        return dict(zip(keys, row))

    def upsert_review_state(self, word_id: int, n: int, interval_days: int, ease: float,
                            due_date: str, consec_correct: int, consec_wrong: int,
                            mastered: int = 0, commit: bool = True,
                            stability: float = 0, difficulty: float = 0,
                            fsrs_state: int = 1, fsrs_step: int = 0,
                            last_review: str = "", reps: int = 0, lapses: int = 0,
                            mastery_state: str | None = None,
                            mastery_src: str | None = None,
                            mastery_lapses: int | None = None):
        self._execute(
            "INSERT INTO review_state(word_id, n, interval_days, ease, due_date,"
            " consecutive_correct, consecutive_wrong, mastered,"
            " stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses,"
            " mastery_state, mastery_src, mastery_lapses)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,COALESCE(?,'learning'),COALESCE(?,''),?)"
            " ON CONFLICT(word_id) DO UPDATE SET n=excluded.n,"
            " interval_days=excluded.interval_days, ease=excluded.ease,"
            " due_date=excluded.due_date,"
            " consecutive_correct=excluded.consecutive_correct,"
            " consecutive_wrong=excluded.consecutive_wrong,"
            " mastered=excluded.mastered,"
            " stability=excluded.stability, difficulty=excluded.difficulty,"
            " fsrs_state=excluded.fsrs_state, fsrs_step=excluded.fsrs_step,"
            " last_review=excluded.last_review, reps=excluded.reps, lapses=excluded.lapses,"
            " mastery_state=COALESCE(excluded.mastery_state, review_state.mastery_state),"
            " mastery_src=COALESCE(excluded.mastery_src, review_state.mastery_src),"
            " mastery_lapses=COALESCE(excluded.mastery_lapses, review_state.mastery_lapses)",
            (word_id, n, interval_days, ease, due_date, consec_correct, consec_wrong, mastered,
             stability, difficulty, fsrs_state, fsrs_step, last_review, reps, lapses,
             mastery_state, mastery_src, mastery_lapses),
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

    @staticmethod
    def _retrievability(now_d, last_review: str, stability, interval_days) -> float:
        """可提取性 R = 0.9 ^ (距上次复习天数 / stability)。越低越可能忘，越该先复习。"""
        import datetime as _dt
        try:
            days = max(0.0, (now_d - _dt.date.fromisoformat((last_review or "")[:10])).days)
        except Exception:
            days = max(0.0, float(interval_days or 0))
        return 0.9 ** (days / max(float(stability or 0), 1.0))

    RISK_BAND_HIGH = 0.5    # R < 0.5 → 高危档（可配置）
    RISK_BAND_SAFE = 0.85   # R ≥ 0.85 → 安全档

    @classmethod
    def _risk_band(cls, r: float) -> int:
        """遗忘风险分档（V2.1，阈值依据生产分布：R<0.5 占 249 张、0.5~0.85 仅 52 张）。

        0 = 高危（R < 0.5，约 0.9^7 天/稳定性）
        1 = 警戒（0.5 ≤ R < 0.85）
        2 = 安全（R ≥ 0.85）
        排序规则：先比风险档，再比真题频率 —— 频率不会把高危词压到低危词后面。
        """
        r = float(r or 0.0)
        return 0 if r < cls.RISK_BAND_HIGH else (1 if r < cls.RISK_BAND_SAFE else 2)

    @staticmethod
    def _freq_factor(freq) -> float:
        """真题频率权重（对数刻度）：freq=0 → 1.0，freq≈270 → 1.5。

        一个词出现 270 次和一个词出现 1 次，遗忘概率相同时前者对分数的
        边际收益高得多；最多把优先级提升 50%，不颠倒「快忘了 vs 很熟」。
        """
        import math as _math
        return 1.0 + 0.5 * (_math.log1p(max(0, int(freq or 0))) / _math.log1p(270.0))

    @staticmethod
    def _days_since(today_d, last_review: str, interval_days) -> int:
        import datetime as _dt
        try:
            return max(0, (today_d - _dt.date.fromisoformat((last_review or "")[:10])).days)
        except Exception:
            return max(0, int(interval_days or 0))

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
            + self._not_blocked_cond("w")
            + self._learn_or_pinned_cond(deck_id, "w")
            + self._cross_deck_review_cond(deck_id, "w"),
            (deck_id, today),
        )
        try:
            today_d = _dt.date.fromisoformat(today)
        except Exception:
            today_d = _dt.date.today()
        out = []
        for r in rows:
            if not eligibility.is_eligible(r[1], r[12]):
                continue
            d = self._word_dict(r[:8])
            d["due_date"], d["interval_days"] = r[8], r[9]
            # 可提取性 R：越低越该复习
            R = self._retrievability(today_d, r[11], r[10], r[9])
            freq = int(r[12] or 0)
            d["_risk"] = R
            d["_freq"] = freq
            d["_days"] = self._days_since(today_d, r[11], r[9])
            # 兼容旧字段（离线模拟/旧排序对照用）
            d["_prio"] = R / self._freq_factor(freq)
            d["exam_freq"] = freq
            out.append(d)
        # V2.1 分层比较：风险档 → 真题频率 → 逾期天数 → 日期种子扰动
        import random as _random
        rnd = _random.Random(today)
        for it in out:
            it["_jit"] = rnd.random() * 0.005
        out.sort(key=lambda x: (self._risk_band(x["_risk"]), -x["_freq"],
                                -x["_days"], x["_jit"]))
        for it in out:
            it.pop("_jit", None)
        return out[:limit]

    def learned_words(self, deck_id: int, limit: int, exclude_ids=None,
                      today: str = "", within_days=None,
                      skip_reviewed_days: int = 0) -> list[dict]:
        """已学过但（可能）未到期的词 —— 复习量不足时补足用。

        **这是「鬼打墙」的关键路径**：到期词不够时，学习计划会从这里补足。
        旧实现 `ORDER BY due_date ASC` 每天返回同一批词，用户连续几天看到
        完全相同的顺序。现在改为：
        - 候选池 = 最久未复习的前 3×limit 个（保证优先补该补的）
        - 池内按「日期种子」洗牌 → 同一天稳定、换一天顺序变化
        - 排除已掌握（mastered=1）
        - within_days：只补「未来 N 天内也会到期」的词（避免早早复习没到点的词）
        - skip_reviewed_days：排除「最近 N 天已经复习过」的词（N=1 即今天）。
          到期池枯竭时补足会把刚背过的词再发一遍（2026-11-24 用户投诉
          「中考复习又是背过的」），因此学习侧统一传 3。
        """
        sql = ("SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
               " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
               " COALESCE(w.exam_freq, 0), COALESCE(r.last_review, ''),"
               " COALESCE(r.stability, 0) FROM words w"
               " JOIN review_state r ON r.word_id = w.id"
               " WHERE w.deck_id=? AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
               " AND COALESCE(r.mastered, 0) = 0"
               + self._not_blocked_cond("w")
               + self._learn_or_pinned_cond(deck_id, "w")
               + self._cross_deck_review_cond(deck_id, "w"))
        params = [deck_id]
        ex = [int(i) for i in (exclude_ids or [])]
        if ex:
            sql += " AND w.id NOT IN (%s)" % ",".join("?" * len(ex))
            params += ex
        if skip_reviewed_days:
            # 排除「最近 N 天已经复习过」的词（N=1 即今天）。
            # 到期池枯竭时补足会把刚背过的词再发一遍 → 用户投诉「又是背过的」。
            import datetime as _dt3
            base = today or _dt3.date.today().isoformat()
            try:
                cutoff = (_dt3.date.fromisoformat(base)
                          - _dt3.timedelta(days=max(0, int(skip_reviewed_days) - 1))).isoformat()
            except Exception:
                cutoff = base
            sql += " AND COALESCE(r.last_review, '') < ?"
            # 同时排除「最近 N 天在任意会话里出现过」的词（含额外练习/答错未计入间隔的），
            # 否则 extra_practice 词 last_review 不变，会在下一轮又冒出来
            sql += (" AND w.id NOT IN (SELECT word_id FROM session_answers"
                    " WHERE answered_at >= ?)")
            params += [cutoff, cutoff]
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
        import datetime as _dt2
        try:
            _today_d = _dt2.date.fromisoformat(today or _dt2.date.today().isoformat())
        except Exception:
            _today_d = _dt2.date.today()
        for r in rows:
            if not eligibility.is_eligible(r[1], r[10]):
                continue
            d = self._word_dict(r[:8])
            d["due_date"], d["interval_days"] = r[8], r[9]
            d["exam_freq"] = int(r[10] or 0)
            d["_lr"] = r[11] or ""
            # 与到期队列同一套「遗忘风险 × 真题频率」口径，补足卡也按该口径排
            _risk = self._retrievability(_today_d, r[11], r[12], r[9])
            d["_risk"] = _risk
            d["_freq"] = d["exam_freq"]
            d["_days"] = self._days_since(_today_d, r[11], r[9])
            d["_prio"] = _risk / self._freq_factor(d["exam_freq"])
            out.append(d)
        # 池内再排一次：风险档 → 频率 → 逾期天数 → 日期种子微扰
        import random as _random
        rnd = _random.Random(today or "")
        for it in out:
            it["_jit"] = rnd.random() * 0.001
        out.sort(key=lambda x: (self._risk_band(x["_risk"]), -x["_freq"],
                                -x["_days"], x["_jit"]))
        for it in out:
            it.pop("_lr", None)
            it.pop("_jit", None)
        return out[:limit]

    def today_formal_review_count(self, deck_id: int, today: str) -> int:
        """今天该词库已完成的**正式复习**卡数（event_type=formal_review）。"""
        rows = self._query(
            "SELECT COUNT(*) FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " WHERE s.deck_id = ? AND a.event_type = 'formal_review'"
            " AND date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) = ?",
            (deck_id, today))
        return int(rows[0][0]) if rows else 0

    def today_extra_practice_count(self, deck_id: int, today: str) -> int:
        """今天该词库的**强化练习**卡数（未到期被补进来的卡）。"""
        rows = self._query(
            "SELECT COUNT(*) FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " WHERE s.deck_id = ? AND a.event_type = 'extra_practice'"
            " AND date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) = ?",
            (deck_id, today))
        return int(rows[0][0]) if rows else 0

    def new_learned_today(self, deck_id: int, today: str) -> int:
        """今天该词库已经学了几个新词。

        每日新词配额（中考 30 / 专升本 30）是**一天**的量，要跨轮累计扣减；
        否则每开一轮都重新给 30 个新词，进度被重置（2026-11-25 用户投诉「吞新学词」）。
        """
        rows = self._query(
            "SELECT COUNT(*) FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " WHERE s.deck_id = ? AND a.is_new = 1"
            " AND date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) = ?",
            (deck_id, today))
        return int(rows[0][0]) if rows else 0

    # ---------- 教程进度上云 + 作文批改历史（2026-11-25） ----------
    def tutorial_progress_all(self) -> dict:
        rows = self._query(
            "SELECT tutorial_id, done, speed, ex_best, ex_total, updated_at FROM tutorial_progress")
        return {int(r[0]): {"done": bool(r[1]), "speed": bool(r[2]),
                            "ex_best": r[3], "ex_total": r[4], "updated_at": r[5]} for r in rows}

    def tutorial_progress_set(self, tid: int, done=None, speed=None,
                              ex_best=None, ex_total=None) -> dict:
        import datetime as _dt
        ts = _dt.datetime.now().isoformat(timespec="seconds")
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO tutorial_progress(tutorial_id, done, speed, updated_at)"
                " VALUES(?,0,0,?)", (int(tid), ts))
            sets, params = [], []
            if done is not None:
                sets.append("done=?"); params.append(1 if done else 0)
            if speed is not None:
                sets.append("speed=?"); params.append(1 if speed else 0)
            if ex_best is not None:
                sets.append("ex_best=?"); params.append(int(ex_best))
            if ex_total is not None:
                sets.append("ex_total=?"); params.append(int(ex_total))
            if sets:
                sets.append("updated_at=?"); params.append(ts)
                self._conn.execute(
                    "UPDATE tutorial_progress SET " + ",".join(sets) + " WHERE tutorial_id=?",
                    tuple(params) + (int(tid),))
            self._conn.commit()
        return self.tutorial_progress_all().get(int(tid), {})

    def essay_review_add(self, prompt: str, essay: str, review: str, source: str) -> int:
        import datetime as _dt
        ts = _dt.datetime.now().isoformat(timespec="seconds")
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO essay_reviews(prompt, essay, review, source, created_at)"
                " VALUES(?,?,?,?,?)",
                ((prompt or "")[:200], (essay or "")[:2000], (review or "")[:8000], source or "", ts))
            self._conn.commit()
            return int(cur.lastrowid)

    def essay_reviews_list(self, limit: int = 20) -> list:
        rows = self._query(
            "SELECT id, prompt, essay, review, source, created_at FROM essay_reviews"
            " ORDER BY id DESC LIMIT ?", (max(1, min(100, int(limit))),))
        return [{"id": r[0], "prompt": r[1], "essay": r[2], "review": r[3],
                 "source": r[4], "created_at": r[5]} for r in rows]

    def due_count(self, deck_id: int, today: str) -> int:
        rows = self._query(
            "SELECT w.word FROM words w JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.due_date <= ?"
            " AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
            " AND COALESCE(r.mastered, 0) = 0"
            + self._not_blocked_cond("w")
            + self._learn_or_pinned_cond(deck_id, "w")
            + self._cross_deck_review_cond(deck_id, "w"),
            (deck_id, today))
        return sum(1 for (w,) in rows if eligibility.is_eligible(w))

    def upcoming_due_count(self, deck_id: int, today: str, days: int = 7) -> int:
        """未来 N 天(不含今天)到期复习数 —— 首页「未来复习压力」。"""
        import datetime as _dt
        end = (_dt.date.fromisoformat(today) + _dt.timedelta(days=days)).isoformat()
        rows = self._query(
            "SELECT w.word FROM words w JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.due_date > ? AND r.due_date <= ?"
            " AND (r.reps > 0 OR r.n > 0 OR r.interval_days > 0)"
            + self._not_blocked_cond("w")
            + self._learn_or_pinned_cond(deck_id, "w"),
            (deck_id, today, end))
        return sum(1 for (w,) in rows if eligibility.is_eligible(w))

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

    # ================= V3 能力模型 =================

    def record_ability(self, word_id, dim: str, correct: bool, quality: int = 0,
                       mode: str = "", source: str = "", meta: str = "",
                       ts: str = "") -> None:
        """记录一次能力事件（四维分账），并更新聚合表。"""
        import datetime as _dt
        ts = ts or _dt.datetime.now().isoformat(timespec="seconds")
        self._execute(
            "INSERT INTO ability_events(word_id, dim, mode, correct, quality, ts, source, meta)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (word_id, dim, mode, 1 if correct else 0, int(quality or 0), ts, source, meta))
        if word_id is None:
            self._commit()
            return
        self._execute(
            "INSERT INTO word_ability(word_id, dim, attempts, correct, last_ts)"
            " VALUES(?,?,1,?,?) ON CONFLICT(word_id, dim) DO UPDATE SET"
            " attempts=word_ability.attempts+1,"
            " correct=word_ability.correct+excluded.correct,"
            " last_ts=excluded.last_ts",
            (word_id, dim, 1 if correct else 0, ts))
        self._commit()

    def ability_summary(self) -> dict:
        """按维度汇总：以 ability_events 为准（含阅读等无单词事件），
        words = 涉及的不同单词数（阅读题不计单词）。"""
        dims = {}
        for dim, att, ok in self._query(
                "SELECT dim, COUNT(*), COALESCE(SUM(correct),0)"
                " FROM ability_events GROUP BY dim"):
            w = self._query(
                "SELECT COUNT(DISTINCT word_id) FROM ability_events"
                " WHERE dim=? AND word_id IS NOT NULL", (dim,))[0][0]
            dims[dim] = {"attempts": int(att), "correct": int(ok),
                         "accuracy": round(ok / att, 4) if att else None,
                         "words": int(w or 0)}
        return dims

    def ability_weak(self, dim: str, limit: int = 20) -> list[dict]:
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, a.attempts, a.correct, a.last_ts"
            " FROM word_ability a JOIN words w ON w.id=a.word_id"
            " WHERE a.dim=? AND a.attempts>=2 AND (1.0*a.correct/a.attempts) < 0.6"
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
        self._commit()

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

    def mark_delayed_for_word(self, word_id: int, correct: bool, quality: int = 0,
                              now: str = "", commit: bool = True,
                              predicted_r: float | None = None,
                              elapsed_days: float | None = None) -> int:
        """把该词已到期的延迟验证（24H/7D/30D）用本次真实复习结果核销。

        只更新 status='pending' 且 due_at<=now 的行；不会凭空补造测试。
        返回本次核销的窗口数。
        """
        import datetime as _dt
        now = now or _dt.datetime.now().isoformat(timespec="seconds")
        rows = self._query(
            "SELECT id, window_hours FROM delayed_tests WHERE word_id=? AND status='pending'"
            " AND due_at <= ? ORDER BY window_hours ASC", (word_id, now))
        if not rows:
            return 0
        # F2：一次复习最多核销一个窗口（最早到期的那一个）；其余已到期的旧窗口
        # 标 skipped，不能拿同一次回答重复充当 24H/7D/30D 三段证据。
        tid, chosen_hours = rows[0][0], rows[0][1]
        self._execute(
            "UPDATE delayed_tests SET tested_at=?, correct=?, quality=?,"
            " status='tested' WHERE id=?",
            (now, 1 if correct else 0, int(quality or 0), tid))
        self._execute(
            "INSERT INTO retention_probe(word_id, ts, source, elapsed_days,"
            " predicted_r, correct, quality) VALUES(?,?,?,?,?,?,?)",
            (word_id, now, "delayed_%dh" % int(chosen_hours),
             float(elapsed_days or 0.0), predicted_r,
             1 if correct else 0, int(quality or 0)))
        for (other_id, _hours) in rows[1:]:
            self._execute(
                "UPDATE delayed_tests SET status='skipped' WHERE id=? AND status='pending'",
                (other_id,))
        if commit:
            self._commit()
        return 1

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
        self._commit()
        return {"word_id": rows[0][0], "window_hours": rows[0][1], "correct": bool(correct)}

    # ---------- 阅读解析（AI 草稿 + 证据核验）与错因 ----------

    def reading_explanation_get(self, pid: int, question_no) -> dict | None:
        rows = self._query(
            "SELECT status, evidence, analysis, wrong_options, causes, model, created_at"
            " FROM reading_explanations WHERE pid=? AND question_no=?",
            (int(pid), str(question_no)))
        if not rows:
            return None
        r = rows[0]
        return {"status": r[0], "evidence": r[1], "analysis": r[2],
                "wrong_options": r[3], "causes": r[4], "model": r[5], "created_at": r[6]}

    def reading_explanation_save(self, pid: int, question_no, data: dict) -> None:
        import datetime
        self._conn.execute(
            "INSERT INTO reading_explanations(pid, question_no, status, evidence, analysis,"
            " wrong_options, causes, model, created_at) VALUES(?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(pid, question_no) DO UPDATE SET status=excluded.status,"
            " evidence=excluded.evidence, analysis=excluded.analysis,"
            " wrong_options=excluded.wrong_options, causes=excluded.causes,"
            " model=excluded.model, created_at=excluded.created_at",
            (int(pid), str(question_no), data.get("status", "ai_draft"),
             data.get("evidence", ""), data.get("analysis", ""),
             data.get("wrong_options", ""), data.get("causes", ""),
             data.get("model", ""), datetime.datetime.now().isoformat(timespec="seconds")))
        self._conn.commit()

    def reading_cause_add(self, pid: int, question_no, choice: str, causes: list[str]) -> None:
        import datetime, json
        self._conn.execute(
            "INSERT INTO reading_causes(pid, question_no, choice, causes, ts) VALUES(?,?,?,?,?)",
            (int(pid), str(question_no), str(choice or ""),
             json.dumps(causes, ensure_ascii=False),
             datetime.datetime.now().isoformat(timespec="seconds")))
        self._conn.commit()

    def reading_cause_summary(self, limit: int = 20) -> list[dict]:
        rows = self._query(
            "SELECT causes, COUNT(*) FROM reading_causes GROUP BY causes"
            " ORDER BY COUNT(*) DESC LIMIT ?", (int(limit),))
        return [{"causes": r[0], "count": r[1]} for r in rows]

    def record_retention_probe(self, word_id: int, ts: str, source: str,
                               elapsed_days: float, predicted_r: float | None,
                               correct: bool, quality: int = 0,
                               commit: bool = True) -> None:
        self._execute(
            "INSERT INTO retention_probe(word_id, ts, source, elapsed_days,"
            " predicted_r, correct, quality) VALUES(?,?,?,?,?,?,?)",
            (word_id, ts, source, float(elapsed_days or 0.0), predicted_r,
             1 if correct else 0, int(quality or 0)))
        if commit:
            self._commit()

    def retention_report(self) -> dict:
        """F3 校准：探针的预测 R vs 实际正确率（按桶 + 按来源）。"""
        rows = self._query(
            "SELECT source, elapsed_days, predicted_r, correct FROM retention_probe"
            " WHERE predicted_r IS NOT NULL")
        buckets_def = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.85), (0.85, 0.95), (0.95, 1.01)]
        buckets = [{"lo": lo, "hi": hi, "n": 0, "pred_sum": 0.0, "correct": 0}
                   for lo, hi in buckets_def]
        by_source = {}
        pred_sum = 0.0
        correct_n = 0
        brier = 0.0
        for source, elapsed, pred, ok in rows:
            pred = float(pred or 0.0)
            ok = int(ok or 0)
            pred_sum += pred
            correct_n += ok
            brier += (pred - ok) ** 2
            for b in buckets:
                if b["lo"] <= pred < b["hi"]:
                    b["n"] += 1
                    b["pred_sum"] += pred
                    b["correct"] += ok
                    break
            src = by_source.setdefault(str(source), {"n": 0, "correct": 0,
                                                       "pred_sum": 0.0})
            src["n"] += 1
            src["correct"] += ok
            src["pred_sum"] += pred
        out_b = []
        for b in buckets:
            out_b.append({"lo": b["lo"], "hi": b["hi"], "n": b["n"],
                          "predicted": round(b["pred_sum"] / b["n"], 4) if b["n"] else None,
                          "observed": round(b["correct"] / b["n"], 4) if b["n"] else None})
        out_s = {}
        for k, v in by_source.items():
            out_s[k] = {"n": v["n"], "predicted": round(v["pred_sum"] / v["n"], 4),
                        "observed": round(v["correct"] / v["n"], 4)}
        n = len(rows)
        return {"n": n,
                "predicted_mean": round(pred_sum / n, 4) if n else None,
                "observed_rate": round(correct_n / n, 4) if n else None,
                "brier": round(brier / n, 4) if n else None,
                "buckets": out_b, "by_source": out_s,
                "insufficient": n < 30}

    def delayed_summary(self) -> dict:
        """延迟验证测量流：计划窗口、实际完成延迟、命中率（只读、不做调度）。"""
        out = {}
        for hours, tested, ok, pending, avg_delay in self._query(
                "SELECT window_hours,"
                " SUM(CASE WHEN status='tested' THEN 1 ELSE 0 END),"
                " SUM(CASE WHEN status='tested' AND correct=1 THEN 1 ELSE 0 END),"
                " SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END),"
                " AVG(CASE WHEN status='tested' AND COALESCE(tested_at,'')<>''"
                "          THEN MAX(0.0, julianday(tested_at)-julianday(due_at)) END)"
                " FROM delayed_tests GROUP BY window_hours"):
            out[str(hours)] = {
                "window_hours": int(hours),
                "planned_days": round(int(hours) / 24.0, 2),
                "tested": int(tested or 0), "correct": int(ok or 0),
                "rate": round(ok / tested, 4) if tested else None,
                "pending": int(pending or 0),
                "avg_delay_days": round(float(avg_delay), 2) if avg_delay is not None else None,
                "insufficient": int(tested or 0) < 30}
        return out

    def mastery_overview(self, today: str = "") -> dict:
        """掌握分层 + 期望保留率 vs 延迟实测（只读报告，不参与调度）。"""
        import datetime as _dt
        import math
        today_d = _dt.date.fromisoformat(today[:10]) if today else _dt.date.today()
        rows = self._query(
            "SELECT w.id, COALESCE(r.mastery_state,'learning'), COALESCE(r.lapses,0),"
            " COALESCE(r.mastery_lapses,0), COALESCE(r.stability,0),"
            " COALESCE(r.last_review,''), COALESCE(r.mastered,0),"
            " COALESCE(r.difficulty,0), COALESCE(r.fsrs_state,1), COALESCE(r.fsrs_step,0),"
            " COALESCE(r.due_date,'')"
            " FROM words w LEFT JOIN review_state r ON r.word_id=w.id")
        from .core.srs import retrievability as _retrievability
        tiers = {"new": 0, "learning": 0, "fragile": 0, "stable": 0, "durable": 0}
        learned = 0
        rs = []
        for (wid, state, lapses, baseline, stability, last_review, mastered,
             difficulty, fsrs_state, fsrs_step, due_date) in rows:
            if last_review == "" and int(lapses or 0) == 0 and stability == 0:
                tiers["new"] += 1
                continue
            learned += 1
            state = str(state or "learning")
            lapses, baseline = int(lapses or 0), int(baseline or 0)
            stability = float(stability or 0)
            if state == "long_term" or int(mastered or 0):
                tier = "durable"
            elif state == "consolidating":
                tier = "stable"
            elif state == "relearning" or lapses > baseline or (0 < stability < 3):
                tier = "fragile"
            else:
                tier = "learning"
            tiers[tier] += 1
            rval = _retrievability({
                "word_id": wid, "stability": stability, "difficulty": difficulty,
                "fsrs_state": fsrs_state, "fsrs_step": fsrs_step,
                "last_review": last_review, "due_date": due_date}, today_d)
            if rval is not None:
                rs.append(rval)
        dl = self.delayed_summary()
        tested = sum(v["tested"] for v in dl.values())
        correct = sum(v["correct"] for v in dl.values())
        pending = sum(v["pending"] for v in dl.values())
        return {
            "total": len(rows), "learned": learned, "tiers": tiers,
            "expected_recall": round(sum(rs) / len(rs), 4) if rs else None,
            "measured_recall": round(correct / tested, 4) if tested else None,
            "measured_tested": tested, "measured_correct": correct,
            "delayed_pending": pending,
            "probe": self.retention_report(),
        }

    def audit_candidates(self, deck_id: int, sample: int = 5) -> dict:
        """整库候选审计（V2.1）：按结论分桶计数 + 每桶样例，解释「为什么没选它」。

        只读；用于排查「明明有词却选不到」和覆盖率问题。
        """
        rows = self._query(
            "SELECT id, word, COALESCE(exam_freq,0), COALESCE(in_zsb_syllabus,0)"
            " FROM words WHERE deck_id=?", (deck_id,))
        learned_ids = {r[0] for r in self._query(
            "SELECT word_id FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE w.deck_id=?", (deck_id,))}
        cross_words = {r[0].lower() for r in self._query(
            "SELECT DISTINCT w2.word FROM words w2 JOIN review_state r2 ON r2.word_id=w2.id"
            " WHERE w2.deck_id<>?", (deck_id,))}
        zk = {r[0].lower() for r in self._query(
            "SELECT word FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='zhongkao')")}
        c4 = {r[0].lower() for r in self._query(
            "SELECT word FROM words WHERE deck_id=(SELECT id FROM decks WHERE key='cet4')")}
        is_zk = bool(self._query("SELECT 1 FROM decks WHERE id=? AND key='zhongkao'", (deck_id,)))
        is_c4 = bool(self._query("SELECT 1 FROM decks WHERE id=? AND key='cet4'", (deck_id,)))

        counts: dict[str, int] = {}
        samples: dict[str, list[str]] = {}
        for wid, w, freq, in_syl in rows:
            lw = (w or "").lower()
            ok, reason = eligibility.classify(w, freq)
            if ok and lw in BLOCKED_WORDS:
                key = "EXCLUDED_BLOCKED_WORD"
            elif not ok:
                key = "EXCLUDED_" + reason.upper()
            elif not is_zk and is_c4 and not (in_syl and lw not in zk):
                key = "EXCLUDED_DECK_RULE"
            elif not is_zk and not is_c4 and not (lw in c4 and lw not in zk):
                key = "EXCLUDED_DECK_RULE"
            elif wid in learned_ids:
                key = "LEARNED_HERE"
            elif lw in cross_words:
                key = "EXCLUDED_LEARNED_IN_OTHER_DECK"
            else:
                key = "NEW_CANDIDATE"
            counts[key] = counts.get(key, 0) + 1
            if key != "NEW_CANDIDATE":
                samples.setdefault(key, [])
                if len(samples[key]) < sample:
                    samples[key].append(w)
        return {"deck_id": deck_id, "total_words": len(rows),
                "counts": counts, "samples": samples,
                "new_candidates": counts.get("NEW_CANDIDATE", 0)}

    def explain_candidate(self, deck_id: int, word: str, today: str = "") -> dict:
        """解释某个词为什么在/不在学习队列（V2.1 可观测性，只读）。

        返回逐层判定：是否存在 → 准入 → 分库规则 → 跨词库去重 → 已学/到期/掌握状态，
        以及最终「本应作为新词 / 复习 / 不入选」的结论。
        """
        import datetime as _dt
        today = today or _dt.date.today().isoformat()
        rows = self._query(
            "SELECT id, word, COALESCE(exam_freq,0), COALESCE(in_zsb_syllabus,0)"
            " FROM words WHERE deck_id=? AND LOWER(word)=LOWER(?) LIMIT 1",
            (deck_id, (word or "").strip()))
        if not rows:
            return {"found": False, "word": word, "conclusion": "NOT_IN_DECK"}
        wid, w, freq, in_syl = rows[0]
        ok, reason = eligibility.classify(w, freq)
        status = eligibility.admission(w, freq)
        blocked = w.lower() in BLOCKED_WORDS
        rs = self.get_review_state(wid)

        # 分库规则
        if self._is_zhongkao(deck_id):
            deck_ok, deck_reason = True, "中考全量"
        elif self._is_cet4(deck_id):
            deck_ok = bool(in_syl) and not self._query(
                "SELECT 1 FROM words w2 JOIN decks d ON d.id=w2.deck_id"
                " WHERE d.key='zhuanshengben' AND LOWER(w2.word)=LOWER(?) LIMIT 1", (w,))
            deck_reason = "四级仅收专升本词库漏录的考纲词"
        else:
            deck_ok = self._query(
                "SELECT 1 FROM words w2 WHERE w2.deck_id=(SELECT id FROM decks WHERE key='cet4')"
                " AND LOWER(w2.word)=LOWER(?) LIMIT 1", (w,)) and not self._query(
                "SELECT 1 FROM words w2 WHERE w2.deck_id=(SELECT id FROM decks WHERE key='zhongkao')"
                " AND LOWER(w2.word)=LOWER(?) LIMIT 1", (w,))
            deck_ok = bool(deck_ok)
            deck_reason = "专升本只背 core 层（四级有、中考无）"

        # 跨词库已学
        cross = self._query(
            "SELECT d.key FROM words w2 JOIN decks d ON d.id=w2.deck_id"
            " JOIN review_state r2 ON r2.word_id=w2.id"
            " WHERE d.id<>? AND LOWER(w2.word)=LOWER(?) LIMIT 1", (deck_id, w))
        learned_other = cross[0][0] if cross else None

        learned = rs is not None
        mastered = bool(rs and rs.get("mastered"))
        due = bool(rs and (rs.get("due_date") or "") and (rs.get("due_date") or "") <= today
                   and not mastered)
        collected = bool(rs and rs.get("collected"))

        if not ok:
            conclusion = "EXCLUDED_" + reason.upper()
        elif blocked:
            conclusion = "EXCLUDED_BLOCKED_WORD"
        elif not deck_ok:
            conclusion = "EXCLUDED_DECK_RULE"
        elif learned and mastered:
            conclusion = "MASTERED_ONLY_RECALL"
        elif learned and due:
            conclusion = "REVIEW_DUE"
        elif learned:
            conclusion = "NOT_DUE_YET"
        elif learned_other:
            conclusion = "EXCLUDED_LEARNED_IN_OTHER_DECK"
        else:
            conclusion = "NEW_WORD_CANDIDATE"

        return {
            "found": True, "word_id": wid, "word": w, "exam_freq": int(freq or 0),
            "admission": status, "eligibility_ok": ok, "eligibility_reason": reason,
            "blocked_word": blocked, "deck_rule_ok": deck_ok, "deck_rule": deck_reason,
            "learned_here": learned, "learned_other_deck": learned_other,
            "mastered": mastered, "due": due, "collected": collected,
            "due_date": (rs or {}).get("due_date"), "last_review": (rs or {}).get("last_review"),
            "mastery_state": (rs or {}).get("mastery_state"),
            "conclusion": conclusion,
        }

    def new_word_pool(self, deck_id: int) -> list[dict]:
        """某词库全部「尚未首学且通过准入规则」的词（学习取词唯一来源）。"""
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, w.exam_freq FROM words w"
            " LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_learned_cond(deck_id, "w"),
            (deck_id,))
        out = []
        for r in rows:
            name = r[1]
            if not eligibility.is_eligible(name, r[8] or 0):
                continue
            d = dict(zip(("id", "word", "phonetic", "meaning", "example", "example_cn",
                          "example_video", "mnemonic"), r[:8]))
            d["exam_freq"] = r[8] or 0
            out.append(d)
        return out

    def new_word_count(self, deck_id: int) -> int:
        """尚未首学的有效新词数（与 new_word_pool 完全同口径）。"""
        rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w"
            " LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + self._cross_deck_learned_cond(deck_id, "w"),
            (deck_id,))
        return sum(1 for (w, f) in rows if eligibility.is_eligible(w, f))

    def cross_deck_learned_count(self, deck_id: int) -> int:
        """池内合法、本库未学，但已在其他词库学过的词数（已学覆盖，不算新词）。"""
        rows = self._query(
            "SELECT w.word, COALESCE(w.exam_freq,0) FROM words w"
            " LEFT JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.word_id IS NULL" + self._not_blocked_cond("w")
            + self._learn_cond(deck_id, "w")
            + " AND LOWER(w.word) IN ("
              "SELECT LOWER(w2.word) FROM words w2"
              " JOIN review_state r2 ON r2.word_id = w2.id"
              " WHERE w2.deck_id <> ?)",
            (deck_id, deck_id))
        return sum(1 for (w, f) in rows if eligibility.is_eligible(w, f))

    def pool_covered_count(self, deck_id: int) -> int:
        """池内已覆盖数 = 本库已学 + 跨库已学（用于进度/二轮判断）。"""
        return self.pool_learned_count(deck_id) + self.cross_deck_learned_count(deck_id)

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
            " review_count, correct, wrong, streak_best, COALESCE(settled_at,'')"
            " FROM study_sessions WHERE id=?",
            (session_id,),
        )
        if not rows:
            return None
        row = rows[0]
        keys = ("id", "deck_id", "session_type", "started_at", "ended_at", "new_count",
                "review_count", "correct", "wrong", "streak_best", "settled_at")
        return dict(zip(keys, row))

    def update_session_answered(self, session_id: int, correct: int, wrong: int,
                                streak_best: int, commit: bool = True):
        self._execute(
            "UPDATE study_sessions SET correct=?, wrong=?, streak_best=? WHERE id=?",
            (correct, wrong, streak_best, session_id),
        )
        if commit:
            self._commit()

    def set_session_rule_version(self, session_id: int, version: str):
        self._exec("UPDATE study_sessions SET rule_version=? WHERE id=?", (version, session_id))

    def end_session(self, session_id: int, ended_at: str):
        self._exec("UPDATE study_sessions SET ended_at=? WHERE id=?", (ended_at, session_id))

    def mark_session_settled(self, session_id: int, at: str):
        """标记该会话已写入每日统计（兼容字段；真正的幂等由 daily_settlements 保证）。"""
        self._exec("UPDATE study_sessions SET settled_at=? WHERE id=?", (at, session_id))

    def get_settlement(self, session_id: int, date_str: str) -> dict:
        rows = self._query(
            "SELECT new_count, review_count, correct, wrong FROM daily_settlements"
            " WHERE session_id=? AND date=?", (session_id, date_str))
        if not rows:
            return {"new_count": 0, "review_count": 0, "correct": 0, "wrong": 0}
        r = rows[0]
        return {"new_count": int(r[0] or 0), "review_count": int(r[1] or 0),
                "correct": int(r[2] or 0), "wrong": int(r[3] or 0)}

    def put_settlement(self, session_id: int, date_str: str, new: int, review: int,
                       correct: int, wrong: int):
        self._execute(
            "INSERT INTO daily_settlements(session_id, date, new_count, review_count,"
            " correct, wrong) VALUES(?,?,?,?,?,?)"
            " ON CONFLICT(session_id, date) DO UPDATE SET new_count=excluded.new_count,"
            " review_count=excluded.review_count, correct=excluded.correct, wrong=excluded.wrong",
            (session_id, date_str, new, review, correct, wrong))

    def add_session_cards(self, session_id: int, cards: list[tuple]):
        """cards: (word_id, is_new, position[, is_recall[, reason_json]])。"""
        rows = []
        for c in cards:
            reason = c[4] if len(c) >= 5 else ""
            rows.append((session_id, c[0], c[1], c[2],
                         int(c[3]) if len(c) >= 4 else 0, reason or ""))
        with self._lock:
            self._conn.executemany(
                "INSERT INTO session_cards(session_id, word_id, is_new, position,"
                " is_recall, reason) VALUES(?,?,?,?,?,?)",
                rows,
            )
            self._conn.commit()

    def card_reason(self, session_id: int, word_id: int) -> str:
        rows = self._query(
            "SELECT COALESCE(reason,'') FROM session_cards WHERE session_id=? AND word_id=?",
            (session_id, word_id))
        return rows[0][0] if rows else ""

    def card_is_recall(self, session_id: int, word_id: int) -> bool:
        rows = self._query(
            "SELECT is_recall FROM session_cards WHERE session_id=? AND word_id=? LIMIT 1",
            (session_id, word_id))
        return bool(rows and rows[0][0])

    def session_is_merged_round2(self, session_id: int) -> bool:
        """该会话是否为二轮合并复习（中考池 + 专升本核心池）。"""
        rows = self._query(
            "SELECT 1 FROM session_cards WHERE session_id=? AND reason LIKE '%MERGED_ROUND2%' LIMIT 1",
            (session_id,))
        return bool(rows)

    def stale_words(self, deck_id: int, cutoff: str, limit: int,
                    exclude_ids: set[int] | None = None) -> list[dict]:
        """最久没复习过的词（含已掌握），用于每轮的老词抽查回访。

        cutoff: 只取 last_review <= cutoff 的词（例如 21 天前），保证不会把
        最近刚复习过的词再拉进来。按 last_review 升序（越久没见越靠前）。
        """
        ex = set(exclude_ids or ())
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
            " COALESCE(r.stability,0), COALESCE(r.last_review,''), COALESCE(w.exam_freq,0),"
            " COALESCE(r.mastered,0)"
            " FROM words w JOIN review_state r ON r.word_id = w.id"
            " WHERE w.deck_id=? AND r.last_review <> '' AND r.last_review <= ?"
            " ORDER BY r.last_review ASC, r.due_date ASC LIMIT ?",
            (deck_id, cutoff, limit + len(ex) + 10))
        import datetime as _dt
        today_d = _dt.date.today()
        out = []
        for r in rows:
            if r[0] in ex:
                continue
            risk = self._retrievability(today_d, r[11], r[10], r[9])
            out.append({"id": r[0], "word": r[1], "phonetic": r[2], "meaning": r[3],
                        "example": r[4], "example_cn": r[5], "example_video": r[6],
                        "mnemonic": r[7], "due_date": r[8], "interval_days": r[9],
                        "stability": r[10], "last_review": r[11],
                        "exam_freq": int(r[12] or 0), "mastered": r[13],
                        "_risk": risk, "_freq": int(r[12] or 0),
                        "_days": self._days_since(today_d, r[11], r[9])})
        # V2.1：回访候选也按「风险档 → 频率 → 越久未见」排序，避免回访挤掉更该复习的
        out.sort(key=lambda c: (self._risk_band(c["_risk"]), -c["_freq"],
                                c["last_review"] or ""))
        return out[:limit]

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
                   response_time_ms: int, is_new: bool, commit: bool = True,
                   answered_at: str = "", event_type: str = "",
                   is_formal: bool = True, modality: str = "recall",
                   first_try_correct: int = -1, attempts: int = 1,
                   saw_answer: int = 0, hints_used: int = 0):
        """记录一次答题事件。

        event_type: first_learn / formal_review / extra_practice / spelling / dictate / legacy
        is_formal:  是否属于正式 SRS 复习（会更新 FSRS 排程的才算）
        """
        if not event_type:
            event_type = "first_learn" if is_new else ("formal_review" if is_formal else "extra_practice")
        self._execute(
            "INSERT INTO session_answers(session_id, word_id, quality, response_time_ms,"
            " is_new, answered_at, event_type, is_formal, modality,"
            " first_try_correct, attempts, saw_answer, hints_used)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (session_id, word_id, quality, response_time_ms, 1 if is_new else 0,
             answered_at, event_type, 1 if is_formal else 0, modality,
             first_try_correct, attempts, saw_answer, hints_used),
        )
        if commit:
            self._commit()

    def update_answer(self, session_id: int, word_id: int, quality: int,
                      response_time_ms: int, commit: bool = True,
                      answered_at: str = "", first_try_correct: int = -1,
                      attempts: int = 1, saw_answer: int = 0, hints_used: int = 0):
        """重学卡重答：更新为最终结果（不新增记录，保证一个词只统计一次）。"""
        self._execute(
            "UPDATE session_answers SET quality=?, response_time_ms=?, answered_at=?,"
            " first_try_correct=?, attempts=?, saw_answer=?, hints_used=?"
            " WHERE session_id=? AND word_id=?",
            (quality, response_time_ms, answered_at, first_try_correct, attempts,
             saw_answer, hints_used, session_id, word_id))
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
        """下一张未作答卡：先主卡；重学卡到达间隔后插入；主卡耗尽再兜底重学。"""
        answered = self._query(
            "SELECT COUNT(*) FROM session_answers WHERE session_id=?", (session_id,))[0][0]
        rows = self._query(
            "SELECT r.word_id, r.is_new, r.position, w.word, w.phonetic, w.meaning,"
            " w.example, w.example_cn, w.example_video FROM session_retry r"
            " JOIN words w ON w.id = r.word_id"
            " WHERE r.session_id=? AND r.consumed=0 AND COALESCE(r.ready_after,0) <= ?"
            " ORDER BY r.position LIMIT 1", (session_id, int(answered)))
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
            # 主卡耗尽但还有未到间隔的重学卡：兜底，避免丢卡
            rows = self._query(
                "SELECT r.word_id, r.is_new, r.position, w.word, w.phonetic, w.meaning,"
                " w.example, w.example_cn, w.example_video FROM session_retry r"
                " JOIN words w ON w.id = r.word_id"
                " WHERE r.session_id=? AND r.consumed=0"
                " ORDER BY r.position LIMIT 1", (session_id,))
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

    def card_modality_hint(self, session_id: int, word_id: int) -> str:
        """返回二轮卡片的题型标记（active_recall / recognition），旧会话返回空串。"""
        rows = self._query(
            "SELECT reason FROM session_cards WHERE session_id=? AND word_id=? LIMIT 1",
            (session_id, word_id))
        if not rows:
            return ""
        try:
            reasons = json.loads(rows[0][0] or "[]")
        except (ValueError, TypeError):
            return ""
        if "ACTIVE_RECALL" in reasons:
            return "active_recall"
        if "RECOGNITION" in reasons:
            return "recognition"
        return ""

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

    def today_answer_stats(self, date_str: str) -> dict:
        """当天逐卡答题的实时汇总（不依赖会话是否已结束）。

        daily_stats 只在 finish_session 时落库，中途退出的进度不会写进去，
        会导致「今日已背 0 张」与「今日背了 N 个词」自相矛盾。
        """
        rows = self._query(
            "SELECT"
            " SUM(CASE WHEN is_new=1 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN is_new=0 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN quality>=3 THEN 1 ELSE 0 END),"
            " SUM(CASE WHEN quality<3 THEN 1 ELSE 0 END)"
            " FROM session_answers"
            " WHERE date(COALESCE(NULLIF(answered_at,''), '')) = ?",
            (date_str,))
        r = rows[0] if rows else (0, 0, 0, 0)
        return {"new_count": int(r[0] or 0), "review_count": int(r[1] or 0),
                "correct": int(r[2] or 0), "wrong": int(r[3] or 0)}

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
        """记录一次作答 + WP7 语法间隔（1/3/7/16/35 天，答错回到 1 天）。"""
        from .core import flags
        today = date.today()
        row = self._query(
            "SELECT COALESCE(interval_days,0) FROM grammar_seen WHERE question_no=?",
            (question_no,))
        cur_interval = int(row[0][0] or 0) if row else 0
        ladder = (1, 3, 7, 16, 35)
        if correct:
            nxt = next((x for x in ladder if x > cur_interval), ladder[-1])
        else:
            nxt = 1
        due = (today + timedelta(days=nxt)).isoformat() if flags.enabled("grammar_spacing", True) else ""
        self._exec(
            "INSERT INTO grammar_seen(question_no, seen, correct, last_seen, due_date, interval_days)"
            " VALUES(?,1,?,?,?,?)"
            " ON CONFLICT(question_no) DO UPDATE SET"
            " seen=grammar_seen.seen+1,"
            " correct=grammar_seen.correct+excluded.correct,"
            " last_seen=excluded.last_seen,"
            " due_date=CASE WHEN ? THEN excluded.due_date ELSE grammar_seen.due_date END,"
            " interval_days=CASE WHEN ? THEN excluded.interval_days ELSE grammar_seen.interval_days END",
            (question_no, 1 if correct else 0, today.isoformat(), due, nxt,
             1 if flags.enabled("grammar_spacing", True) else 0,
             1 if flags.enabled("grammar_spacing", True) else 0))

    def grammar_due_nos(self, today: str = "") -> set:
        """到期需要复习的语法题号（due_date <= today 且已安排）。"""
        today = today or date.today().isoformat()
        rows = self._query(
            "SELECT question_no FROM grammar_seen WHERE COALESCE(due_date,'')<>''"
            " AND due_date <= ?", (today,))
        return {int(r[0]) for r in rows}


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

    def record_practice_timing(self, session_id: int, question_no: int,
                               elapsed_ms: int) -> dict:
        ms = max(0, min(int(elapsed_ms or 0), 3600000))
        cur = self._exec(
            "INSERT INTO practice_timing(session_id, question_no, elapsed_ms) VALUES(?,?,?)",
            (int(session_id), int(question_no), ms))
        return {"id": cur.lastrowid, "elapsed_ms": ms}

    def practice_timing_summary(self) -> dict:
        rows = self._query(
            "SELECT COUNT(*), COALESCE(SUM(elapsed_ms),0) FROM practice_timing")
        n, total = int(rows[0][0] or 0), int(rows[0][1] or 0)
        by = {}
        for sid, cnt, sm in self._query(
                "SELECT session_id, COUNT(*), SUM(elapsed_ms) FROM practice_timing"
                " GROUP BY session_id ORDER BY session_id DESC LIMIT 50"):
            by[str(sid)] = {"n": int(cnt or 0), "avg_ms": round((sm or 0) / max(1, cnt)),
                            "total_ms": int(sm or 0)}
        return {"n": n, "total_ms": total, "avg_ms": round(total / n) if n else None,
                "sessions": by}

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
                           correct: int = 0, wrong: int = 0, seconds: int = 0,
                           source: str | None = None):
        self._exec(
            "INSERT INTO daily_stats(date, new_count, review_count, correct, wrong,"
            " study_seconds, source) VALUES(?,?,?,?,?,?,COALESCE(?, 'legacy'))"
            " ON CONFLICT(date) DO UPDATE SET"
            " new_count=daily_stats.new_count+excluded.new_count,"
            " review_count=daily_stats.review_count+excluded.review_count,"
            " correct=daily_stats.correct+excluded.correct,"
            " wrong=daily_stats.wrong+excluded.wrong,"
            " study_seconds=daily_stats.study_seconds+excluded.study_seconds,"
            " source=COALESCE(?, daily_stats.source)",
            (date_str, new, review, correct, wrong, seconds, source, source),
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
        """>= since 的有学习记录日期集合（daily_stats 汇总）。"""
        rows = self._query("SELECT date FROM daily_stats WHERE date >= ?", (since,))
        return {r[0] for r in rows}

    def learning_activity_dates(self, since: str) -> set[str]:
        """>= since 的任意学习活动日期：daily_stats + 逐卡答题 + 已提交周测。

        周测答题记在 weekly_questions、提交时间记在 weekly_assessments，不写
        daily_stats / session_answers；不并入的话周日只做周测会被连续打卡判成
        断签。逐卡答题（含未结束会话）也补进来，避免只靠 daily_stats 漏天。
        """
        dates = set(self.recent_dates(since))
        try:
            rows = self._query(
                "SELECT DISTINCT substr(answered_at, 1, 10) FROM session_answers"
                " WHERE answered_at IS NOT NULL AND answered_at <> '' AND answered_at >= ?",
                (since,))
            dates.update(r[0] for r in rows if r[0])
        except Exception:
            pass
        try:
            rows = self._query(
                "SELECT DISTINCT substr(submitted_at, 1, 10) FROM weekly_assessments"
                " WHERE status = 'completed' AND submitted_at IS NOT NULL"
                " AND submitted_at <> '' AND substr(submitted_at, 1, 10) >= ?",
                (since,))
            dates.update(r[0] for r in rows if r[0])
        except Exception:
            pass
        return dates

    def all_daily_history(self) -> list[dict]:
        """全历史每日统计（升序）—— 学习记录卡/汇总卡数据源。

        只做过周测、没有 daily_stats 的日期补一行零卡记录，保证首页「累计天数」
        和连续打卡口径一致；卡片总数不会被周测题数污染。
        """
        rows = self._query(
            "SELECT date, new_count, review_count, correct, wrong, study_seconds"
            " FROM daily_stats ORDER BY date ASC")
        keys = ("date", "new_count", "review_count", "correct", "wrong", "study_seconds")
        by_date = {r[0]: dict(zip(keys, r)) for r in rows}
        try:
            weekly = self._query(
                "SELECT substr(submitted_at, 1, 10) AS d, COUNT(*) FROM weekly_assessments"
                " WHERE status = 'completed' AND submitted_at IS NOT NULL"
                " AND submitted_at <> '' GROUP BY d ORDER BY d ASC")
            for d, cnt in weekly:
                if d and d not in by_date:
                    by_date[d] = {"date": d, "new_count": 0, "review_count": 0,
                                  "correct": 0, "wrong": 0, "study_seconds": 0}
        except Exception:
            pass
        return [by_date[k] for k in sorted(by_date)]

    def synonym_done_today(self, date_str: str) -> bool:
        return bool(self._query("SELECT 1 FROM synonym_done WHERE date=?", (date_str,)))

    def mark_synonym_done(self, date_str: str) -> None:
        self._exec("INSERT OR IGNORE INTO synonym_done(date) VALUES(?)", (date_str,))
        self._commit()

    # ---------- 句子翻译(2026-10) ----------
    _TR_INTERVALS = (1, 3, 7, 15)   # 错句重练间隔(天); step>4 视为掌握

    # ---------- 翻译请求幂等（request_id） ----------
    def translate_request_get(self, request_id: str):
        """按 request_id 取已保存的判分结果；无记录返回 None。"""
        if not request_id:
            return None
        r = self._query("SELECT sid, mode, answer, result, ts FROM translate_request WHERE request_id=?",
                        (request_id,))
        if not r:
            return None
        d = dict(zip(("sid", "mode", "answer", "result", "ts"), r[0]))
        try:
            d["result"] = json.loads(d.get("result") or "{}")
        except Exception:
            d["result"] = {}
        return d

    def translate_request_put(self, request_id: str, sid: int, mode: str, answer: str,
                              result: dict, ts: str) -> bool:
        """写入请求结果；返回 True 表示本次是首次写入（调用方据此决定是否排期/记历史）。

        依赖 request_id 主键保证幂等：并发下同一 request_id 只有一条能插入成功。
        """
        if not request_id:
            return True
        cur = self._conn.execute(
            "INSERT OR IGNORE INTO translate_request(request_id, sid, mode, answer, result, ts)"
            " VALUES(?,?,?,?,?,?)",
            (request_id, sid, mode, answer, json.dumps(result, ensure_ascii=False), ts))
        self._conn.commit()
        return cur.rowcount > 0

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

    def translate_log_latest_for(self, sid: int, mode: str, answer: Optional[str] = None) -> Optional[dict]:
        """错题本用：取该句最近一次（优先同答案）的 AI 解析记录。"""
        keys = ("id", "sid", "mode", "answer", "verdict", "cause", "ts",
                "analysis", "tense", "pattern", "comment")
        if answer:
            rows = self._query("SELECT id, sid, mode, answer, verdict, cause, ts,"
                               " analysis, tense, pattern, comment FROM translate_log"
                               " WHERE sid=? AND mode=? AND answer=? ORDER BY id DESC LIMIT 1",
                               (sid, mode, answer))
            if rows:
                return dict(zip(keys, rows[0]))
        rows = self._query("SELECT id, sid, mode, answer, verdict, cause, ts,"
                           " analysis, tense, pattern, comment FROM translate_log"
                           " WHERE sid=? AND mode=? ORDER BY id DESC LIMIT 1", (sid, mode))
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

    # ---------- 短语 FSRS 事件 / 幂等（2026-11） ----------
    def phrase_event_add(self, phrase: str, rating: int, formal: bool, day: str, ts: str,
                         request_id: str = "", due_after: str = None,
                         interval_days: int = None) -> bool:
        """写入一次短语作答事件；返回 True = 本次是首次（含正式复习当日唯一约束）。

        request_id 命中或「同一短语同一天已有正式事件」时返回 False，调用方据此跳过 FSRS 更新。
        """
        cur = self._conn.execute(
            "INSERT OR IGNORE INTO phrase_event(phrase, rating, formal, day, ts, request_id, due_after, interval_days)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (phrase, int(rating), 1 if formal else 0, day, ts, request_id or None, due_after, interval_days))
        self._conn.commit()
        return cur.rowcount > 0

    def phrase_event_latest(self, phrase: str):
        r = self._query("SELECT rating, formal, day, ts FROM phrase_event WHERE phrase=? ORDER BY id DESC LIMIT 1",
                        (phrase,))
        return dict(zip(("rating", "formal", "day", "ts"), r[0])) if r else None

    def phrase_event_by_request(self, request_id: str):
        if not request_id:
            return None
        r = self._query("SELECT phrase, rating, formal, day, ts, due_after, interval_days"
                        " FROM phrase_event WHERE request_id=?", (request_id,))
        if not r:
            return None
        return dict(zip(("phrase", "rating", "formal", "day", "ts", "due_after", "interval_days"), r[0]))

    def phrase_due_rows(self, today: str) -> list:
        """到期/逾期短语（按最逾期 → 稳定性低优先）。"""
        rows = self._query(
            "SELECT phrase, due_date, interval_days, reps, correct, wrong, stability, difficulty,"
            " fsrs_state, fsrs_step, lapses FROM phrase_review"
            " WHERE due_date IS NOT NULL AND due_date <= ?"
            " ORDER BY COALESCE(stability, 0) ASC, due_date ASC", (today,))
        keys = ("phrase", "due_date", "interval_days", "reps", "correct", "wrong",
                "stability", "difficulty", "fsrs_state", "fsrs_step", "lapses")
        return [dict(zip(keys, r)) for r in rows]

    def phrase_mistake_rows(self, rating: int = 1) -> list:
        """最近一次评分为指定档（1=Again / 2=Hard）的短语，附复习状态。"""
        rows = self._query(
            "SELECT r.phrase, r.due_date, r.interval_days, r.reps, r.correct, r.wrong,"
            " r.stability, r.fsrs_state, e.ts, e.rating"
            " FROM phrase_review r"
            " JOIN (SELECT phrase, MAX(id) AS mid FROM phrase_event GROUP BY phrase) m ON m.phrase = r.phrase"
            " JOIN phrase_event e ON e.id = m.mid"
            " WHERE e.rating = ? ORDER BY e.ts DESC", (int(rating),))
        keys = ("phrase", "due_date", "interval_days", "reps", "correct", "wrong",
                "stability", "fsrs_state", "last_ts", "last_rating")
        return [dict(zip(keys, r)) for r in rows]

    def phrase_stats_rows(self) -> dict:
        """句级统计：已学/长期保持/到期数。"""
        def one(sql, *a):
            r = self._query(sql, a)
            return (r[0][0] if r and r[0] and r[0][0] is not None else 0)
        return {
            "learned": one("SELECT COUNT(*) FROM phrase_review"),
            "long_term": one("SELECT COUNT(*) FROM phrase_review WHERE fsrs_state=2 AND interval_days>=30"),
            "due": one("SELECT COUNT(*) FROM phrase_review WHERE due_date IS NOT NULL"
                       " AND due_date<=?", __import__("datetime").date.today().isoformat()),
            "again": one("SELECT COUNT(*) FROM phrase_review r JOIN (SELECT phrase, MAX(id) mid FROM phrase_event"
                         " GROUP BY phrase) m ON m.phrase=r.phrase JOIN phrase_event e ON e.id=m.mid WHERE e.rating=1"),
        }

    def phrase_formal_today(self, today: str) -> set:
        """今天已完成正式评分的短语集合（用于计划去重与断点续学）。"""
        rows = self._query("SELECT phrase FROM phrase_event WHERE formal=1 AND day=?", (today,))
        return {r[0] for r in rows}

    def phrase_review_atomic(self, phrase: str, rating: int, formal: bool, day: str, ts: str,
                             request_id: str, sched: dict, correct_n: int, wrong_n: int) -> bool:
        """一个事务内写事件 + 更新 FSRS 状态；返回 True=首次写入。

        事件写不进去（request_id 或「同短语同日正式」唯一约束命中）时回滚，不做任何状态更新。
        """
        try:
            cur = self._conn.execute(
                "INSERT OR IGNORE INTO phrase_event(phrase, rating, formal, day, ts, request_id,"
                " due_after, interval_days) VALUES(?,?,?,?,?,?,?,?)",
                (phrase, int(rating), 1 if formal else 0, day, ts, request_id or None,
                 (sched or {}).get("due_date"), (sched or {}).get("interval_days")))
            if cur.rowcount == 0:
                self._conn.rollback()
                return False
            if sched:
                self._conn.execute(
                    "INSERT INTO phrase_review(phrase, due_date, interval_days, reps, last_review,"
                    " correct, wrong, stability, difficulty, fsrs_state, fsrs_step, lapses)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(phrase) DO UPDATE SET"
                    " due_date=excluded.due_date, interval_days=excluded.interval_days,"
                    " reps=excluded.reps, last_review=excluded.last_review,"
                    " correct=excluded.correct, wrong=excluded.wrong,"
                    " stability=excluded.stability, difficulty=excluded.difficulty,"
                    " fsrs_state=excluded.fsrs_state, fsrs_step=excluded.fsrs_step,"
                    " lapses=excluded.lapses",
                    (phrase, sched["due_date"], sched["interval_days"], sched["reps"],
                     sched["last_review"], correct_n, wrong_n, sched["stability"],
                     sched["difficulty"], sched["fsrs_state"], sched["fsrs_step"], sched["lapses"]))
            else:
                # 额外练习：只累加 correct/wrong，不动任何 FSRS 字段
                self._conn.execute(
                    "UPDATE phrase_review SET correct=?, wrong=? WHERE phrase=?",
                    (correct_n, wrong_n, phrase))
            self._conn.commit()
            return True
        except Exception:
            self._conn.rollback()
            raise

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
        """某天背过的单词明细（去重，含是否新词/答对次数）。

        归属日 = 答题时刻(answered_at)，老数据无答题时刻退回会话开始日，
        跨午夜/跨天续学的答题记到真正作答的那天。
        """
        rows = self._query(
            "SELECT w.word, w.meaning, MAX(a.is_new) AS is_new,"
            " SUM(CASE WHEN a.quality >= 4 THEN 1 ELSE 0 END) AS ok,"
            " COUNT(*) AS cnt, MIN(a.id) AS first_id"
            " FROM session_answers a"
            " JOIN study_sessions s ON s.id = a.session_id"
            " JOIN words w ON w.id = a.word_id"
            " WHERE date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) = ?"
            " GROUP BY w.word ORDER BY first_id",
            (date_str,))
        return [{"word": r[0], "meaning": r[1], "is_new": bool(r[2]),
                 "correct": r[3] or 0, "total": r[4] or 0} for r in rows]

    def days_with_words(self) -> list[dict]:
        """全历史逐日单词明细（路径线总览页数据源，升序）。

        归属日 = 答题时刻(answered_at)，老数据无答题时刻退回会话开始日。
        """
        rows = self._query(
            "SELECT date(COALESCE(NULLIF(a.answered_at,''), s.started_at)) AS d,"
            " w.word, w.meaning,"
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
