# -*- coding: utf-8 -*-
"""PHASE 4B′ 增量迁移（只在副本上执行）。

用法：
    python migrations/migrate_4b.py --src backend/vocabflash.db --dst migrations/_work/vocabflash.copy.db --apply

原则：
1. 只新增表/索引，不修改 words 结构与数据。
2. 用 sqlite3 官方 backup API 复制（正确处理 WAL）。
3. 幂等：重复执行不产生重复数据。
"""
import argparse
import os
import sqlite3
import sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
NOW = datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S+08:00")

SCHEMA = """
PRAGMA foreign_keys = ON;

-- ① 词形（跨 deck 归组用；不替代 words，也不做第二身份源）
CREATE TABLE IF NOT EXISTS lexemes (
  lexeme_key   TEXT PRIMARY KEY,          -- 归一化拼写，如 'bank'
  normalized   TEXT NOT NULL UNIQUE,
  first_seen   TEXT NOT NULL
);

-- ② 行 ID ↔ 词形（protocol word_id = 'W{words.id}'，由适配层生成）
CREATE TABLE IF NOT EXISTS word_lexeme (
  word_id      INTEGER PRIMARY KEY,       -- = words.id，不新建 ID
  lexeme_key   TEXT NOT NULL REFERENCES lexemes(lexeme_key),
  deck_id      INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_word_lexeme_key ON word_lexeme(lexeme_key);

-- ③ 义项（协议 §2）
CREATE TABLE IF NOT EXISTS senses (
  sense_id           TEXT PRIMARY KEY,
  word_id            INTEGER NOT NULL,
  sense_seq          INTEGER NOT NULL,
  version            INTEGER NOT NULL DEFAULT 1,
  part_of_speech     TEXT DEFAULT '',
  definition_en      TEXT DEFAULT '',
  definition_zh      TEXT DEFAULT '',
  definition_full    TEXT DEFAULT '',
  semantic_type      TEXT CHECK (semantic_type IN ('concrete','action','abstract','mixed')),
  photoability       TEXT CHECK (photoability IN ('high','medium','low','not_applicable','unknown')),
  photoability_basis TEXT DEFAULT '',
  evidence_status    TEXT CHECK (evidence_status IN ('source_confirmed','inferred','uncertain','unavailable')),
  confidence         TEXT,
  status             TEXT NOT NULL DEFAULT 'active',
  origin             TEXT NOT NULL DEFAULT 'legacy',
  created_at         TEXT NOT NULL,
  UNIQUE(word_id, sense_seq)
);
CREATE INDEX IF NOT EXISTS idx_senses_word ON senses(word_id);

-- ④ 证据（协议 §8）
CREATE TABLE IF NOT EXISTS sense_evidence (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  sense_id    TEXT NOT NULL REFERENCES senses(sense_id),
  source      TEXT NOT NULL,
  url         TEXT DEFAULT '',
  accessed_at TEXT DEFAULT '',
  quote       TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_sense_evidence ON sense_evidence(sense_id);

-- ⑤ 资产主表（三类共用骨架；授权字段一律不进本表）
CREATE TABLE IF NOT EXISTS assets (
  asset_id            TEXT PRIMARY KEY,
  word_id             INTEGER NOT NULL,
  sense_id            TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type          TEXT NOT NULL CHECK (asset_type IN ('real_photo','programmatic_card','ai_generated')),
  file_path           TEXT NOT NULL,
  sha256              TEXT NOT NULL,
  bytes               INTEGER NOT NULL,
  width               INTEGER DEFAULT 0,
  height              INTEGER DEFAULT 0,
  version             INTEGER NOT NULL DEFAULT 1,
  verdict             TEXT CHECK (verdict IN ('PASS','REVISE','REJECT')),
  verification_status TEXT CHECK (verification_status IN ('verified','not_verified')),
  verdict_by          TEXT DEFAULT '',
  verdict_at          TEXT DEFAULT '',
  verdict_reason      TEXT DEFAULT '',
  source_type         TEXT NOT NULL CHECK (source_type IN ('real_photo','programmatic_card','ai_generated')),
  created_at          TEXT NOT NULL,
  UNIQUE(word_id, sense_id, asset_type, version),
  UNIQUE(sha256)
);

-- ⑥ 实拍元数据（仅 real_photo）
CREATE TABLE IF NOT EXISTS assets_real_photo (
  asset_id           TEXT PRIMARY KEY REFERENCES assets(asset_id),
  source_url         TEXT NOT NULL,
  source_site        TEXT DEFAULT '',
  author             TEXT DEFAULT '',
  author_url         TEXT DEFAULT '',
  license_name       TEXT DEFAULT '',
  license_url        TEXT DEFAULT '',
  commercial_use     TEXT CHECK (commercial_use IN ('allowed','not_allowed','unknown')),
  modification       TEXT CHECK (modification IN ('allowed','not_allowed','unknown')),
  redistribution     TEXT CHECK (redistribution IN ('allowed','not_allowed','unknown')),
  license_status     TEXT CHECK (license_status IN ('license_confirmed','license_inferred','license_unconfirmed')),
  rights_status      TEXT CHECK (rights_status IN ('rights_confirmed','rights_restricted','rights_unknown')),
  attribution_required INTEGER DEFAULT 0,
  tags_hit           INTEGER DEFAULT 0,
  matched_tag        TEXT DEFAULT ''
);

-- ⑦ 词卡元数据（仅 programmatic_card；无实拍授权字段）
CREATE TABLE IF NOT EXISTS assets_card (
  asset_id         TEXT PRIMARY KEY REFERENCES assets(asset_id),
  spec_version     TEXT NOT NULL,
  card_spec_json   TEXT NOT NULL,
  font_license     TEXT DEFAULT 'system',
  icon_license     TEXT DEFAULT 'none',
  display_truncated INTEGER DEFAULT 0
);

-- ⑧ AI 元数据（仅 ai_generated）
CREATE TABLE IF NOT EXISTS assets_ai (
  asset_id           TEXT PRIMARY KEY REFERENCES assets(asset_id),
  model              TEXT NOT NULL,
  generation_task_id TEXT NOT NULL,
  prompt_en_used     TEXT DEFAULT '',
  negative_prompt_used TEXT DEFAULT '',
  seed               INTEGER,
  resolution         TEXT DEFAULT '',
  fallback_reason    TEXT DEFAULT '',
  upstream_failure_receipt_json TEXT DEFAULT '[]'
);

-- ⑨ 入库幂等流水
CREATE TABLE IF NOT EXISTS asset_ingest_log (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id    TEXT NOT NULL,
  sense_id   TEXT NOT NULL,
  sha256     TEXT NOT NULL,
  asset_id   TEXT NOT NULL,
  ingested_at TEXT NOT NULL,
  UNIQUE(task_id, sense_id, sha256)
);

-- ⑩ 任务状态机（协议 §5.1）
CREATE TABLE IF NOT EXISTS task_state (
  task_id   TEXT PRIMARY KEY,
  batch_id  TEXT DEFAULT '',
  agent_id  TEXT DEFAULT '',
  stage     TEXT DEFAULT '',
  strategy  TEXT DEFAULT '',
  status    TEXT NOT NULL CHECK (status IN
    ('PENDING','ASSIGNED','RUNNING','SUBMITTED','ACCEPTED','RETURNED',
     'REJECTED','RETRYING','BLOCKED','HUMAN_REJECTED','FAILED')),
  retry_format   INTEGER DEFAULT 0,
  retry_generate INTEGER DEFAULT 0,
  retry_review   INTEGER DEFAULT 0,
  updated_at TEXT NOT NULL
);

-- ⑪ 批次报告（协议 §15bis）
CREATE TABLE IF NOT EXISTS batch_reports (
  batch_id     TEXT PRIMARY KEY,
  report_json  TEXT NOT NULL,
  generated_at TEXT NOT NULL
);

-- ⑫ 历史枚举映射（只读参考，不改历史值）
CREATE TABLE IF NOT EXISTS legacy_enum_map (
  legacy_value   TEXT PRIMARY KEY,
  protocol_value TEXT NOT NULL,
  note           TEXT DEFAULT ''
);


-- ⑭ 类型-子表一致性强约束（V1.1 补：防止词卡资产被写入实拍授权字段）
CREATE TRIGGER IF NOT EXISTS trg_real_photo_guard
BEFORE INSERT ON assets_real_photo
WHEN (SELECT asset_type FROM assets WHERE asset_id = NEW.asset_id) <> 'real_photo'
BEGIN
  SELECT RAISE(ABORT, 'asset_type mismatch: not real_photo');
END;

CREATE TRIGGER IF NOT EXISTS trg_card_guard
BEFORE INSERT ON assets_card
WHEN (SELECT asset_type FROM assets WHERE asset_id = NEW.asset_id) <> 'programmatic_card'
BEGIN
  SELECT RAISE(ABORT, 'asset_type mismatch: not programmatic_card');
END;

CREATE TRIGGER IF NOT EXISTS trg_ai_guard
BEFORE INSERT ON assets_ai
WHEN (SELECT asset_type FROM assets WHERE asset_id = NEW.asset_id) <> 'ai_generated'
BEGIN
  SELECT RAISE(ABORT, 'asset_type mismatch: not ai_generated');
END;

-- ⑬ 迁移元信息
CREATE TABLE IF NOT EXISTS migration_meta (
  version    TEXT PRIMARY KEY,
  applied_at TEXT NOT NULL,
  note       TEXT DEFAULT ''
);
"""

ENUM_ROWS = [
    ("pixabay",        "REAL_PHOTO",        "Pixabay 原词直搜命中"),
    ("pixabay_search", "SCENE_SEARCH",      "Pixabay 场景短语/搜索命中"),
    ("icon_or_card",   "PROGRAMMATIC_CARD", "Iconify 图标或 Pillow 词卡"),
    ("ai",             "AI_GENERATION",     "AI 生成（兜底）"),
]


def backup(src: str, dst: str):
    # 安全防呆（2026-11-04 补，06 审查 F：原实现 dst==src 时会先删生产库）
    src_abs, dst_abs = os.path.abspath(src), os.path.abspath(dst)
    if src_abs == dst_abs:
        raise SystemExit("拒绝执行：--dst 与 --src 相同，可能删除源数据库")
    if not os.path.isfile(src_abs):
        raise SystemExit(f"拒绝执行：源数据库不存在 {src_abs}")
    os.makedirs(os.path.dirname(dst_abs), exist_ok=True)
    if os.path.exists(dst_abs):
        if os.path.samefile(src_abs, dst_abs):
            raise SystemExit("拒绝执行：--dst 与 --src 指向同一文件（硬链接）")
        os.remove(dst_abs)          # 只删“明确指定的副本目标”，且已确认不是源
    s = sqlite3.connect(f"file:{src_abs}?mode=ro", uri=True)
    d = sqlite3.connect(dst_abs)
    with d:
        s.backup(d)          # 官方 backup API：正确处理 WAL
    s.close(); d.close()


def apply(dst: str):
    con = sqlite3.connect(dst)
    con.executescript(SCHEMA)
    with con:
        for legacy, proto, note in ENUM_ROWS:
            con.execute("INSERT OR REPLACE INTO legacy_enum_map VALUES (?,?,?)", (legacy, proto, note))
        con.execute("INSERT OR REPLACE INTO migration_meta VALUES (?,?,?)",
                    ("PHASE-4B-PRIME-1", NOW, "new tables only; words untouched"))
        # 回填 lexeme + word_lexeme
        rows = con.execute("SELECT id, deck_id, lower(trim(word)) FROM words").fetchall()
        con.executemany("INSERT OR IGNORE INTO lexemes(lexeme_key, normalized, first_seen) VALUES (?,?,?)",
                        [(r[2], r[2], NOW) for r in rows])
        con.executemany("INSERT OR IGNORE INTO word_lexeme(word_id, lexeme_key, deck_id) VALUES (?,?,?)",
                        [(r[0], r[2], r[1]) for r in rows])
        # 回填 1 个 legacy sense / 词（不改 words）
        con.executemany(
            """INSERT OR IGNORE INTO senses
               (sense_id, word_id, sense_seq, version, part_of_speech, definition_en, definition_zh,
                definition_full, semantic_type, photoability, photoability_basis, evidence_status,
                confidence, status, origin, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [("SENSE-W%d-1" % r[0], r[0], 1, 1, '', '', r[2] or '', r[2] or '',
              None, 'unknown', '', 'inferred', None, 'active', 'legacy', NOW)
             for r in con.execute("SELECT w.id, w.deck_id, w.meaning FROM words w").fetchall()])
        con.execute("PRAGMA user_version = 1")
    con.close()


def verify(dst: str):
    con = sqlite3.connect(dst)
    con.execute("PRAGMA foreign_keys = ON")
    res = {}
    res["words"] = con.execute("SELECT COUNT(*) FROM words").fetchone()[0]
    res["id_min_max"] = con.execute("SELECT MIN(id), MAX(id) FROM words").fetchone()
    res["lexemes"] = con.execute("SELECT COUNT(*) FROM lexemes").fetchone()[0]
    res["word_lexeme"] = con.execute("SELECT COUNT(*) FROM word_lexeme").fetchone()[0]
    res["senses"] = con.execute("SELECT COUNT(*) FROM senses").fetchone()[0]
    res["fk_violations"] = con.execute("PRAGMA foreign_key_check").fetchall()
    res["user_version"] = con.execute("PRAGMA user_version").fetchone()[0]
    res["enum_map"] = con.execute("SELECT * FROM legacy_enum_map").fetchall()
    res["new_tables"] = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN "
        "('lexemes','word_lexeme','senses','sense_evidence','assets','assets_real_photo',"
        "'assets_card','assets_ai','asset_ingest_log','task_state','batch_reports',"
        "'legacy_enum_map','migration_meta') ORDER BY name")]
    con.close()
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    backup(a.src, a.dst)
    print("副本已创建:", a.dst, os.path.getsize(a.dst), "bytes")
    if a.apply:
        apply(a.dst)
        print("迁移已应用")
    import json
    print(json.dumps(verify(a.dst), ensure_ascii=False, indent=1, default=str))
