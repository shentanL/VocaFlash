# -*- coding: utf-8 -*-
"""V3.4.1 补丁机制的独立实验：
A) registry_approvals 一次性消费（替代 registry_ctx 全局开关）
B) assets 禁止改 sense/类型/sha/version（防绕过注册门槛）
C) 隔离内容的 sha 禁止重新入库；ingest_log 保留 quarantined 记录
D) 变体同语言校验覆盖 UPDATE
"""
import json
import os
import sqlite3

LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "v34lab")
os.makedirs(LAB, exist_ok=True)
RES = {"sqlite": sqlite3.sqlite_version, "tests": []}

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE lexemes (
  lexeme_id INTEGER PRIMARY KEY AUTOINCREMENT,
  normalized TEXT NOT NULL, lang TEXT NOT NULL,
  registry_status TEXT NOT NULL DEFAULT 'provisional'
                  CHECK (registry_status IN ('provisional','registered')),
  registered_via TEXT, UNIQUE(normalized, lang)
);
CREATE TABLE senses (
  sense_id TEXT PRIMARY KEY,
  word_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  sense_seq INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','retired')),
  UNIQUE(word_id, sense_seq)
);
CREATE TABLE registry_approvals (
  approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
  lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  target_status TEXT NOT NULL CHECK (target_status IN ('provisional','registered')),
  actor TEXT NOT NULL CHECK (actor = 'orchestrator'),
  task_id TEXT NOT NULL,
  reason TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  consumed_at TEXT
);
CREATE TRIGGER trg_approvals_append_only
BEFORE DELETE ON registry_approvals
BEGIN SELECT RAISE(ABORT,'approvals are append-only'); END;
CREATE TRIGGER trg_approvals_no_reuse
BEFORE UPDATE OF lexeme_id, target_status, actor, task_id ON registry_approvals
BEGIN SELECT RAISE(ABORT,'approval identity is immutable'); END;

CREATE TABLE id_registry_events (
  event_id INTEGER PRIMARY KEY AUTOINCREMENT,
  word_id INTEGER NOT NULL, action TEXT NOT NULL,
  previous_status TEXT, new_status TEXT NOT NULL,
  actor TEXT NOT NULL, task_id TEXT NOT NULL, reason TEXT DEFAULT '', ts TEXT NOT NULL
);
CREATE TRIGGER trg_events_append_only_upd BEFORE UPDATE ON id_registry_events
BEGIN SELECT RAISE(ABORT,'events append-only'); END;
CREATE TRIGGER trg_events_append_only_del BEFORE DELETE ON id_registry_events
BEGIN SELECT RAISE(ABORT,'events append-only'); END;

CREATE TRIGGER trg_reg_needs_approval
BEFORE UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
 AND NOT EXISTS (SELECT 1 FROM registry_approvals a
                 WHERE a.lexeme_id = NEW.lexeme_id AND a.target_status = NEW.registry_status
                   AND a.consumed_at IS NULL)
BEGIN SELECT RAISE(ABORT,'no unconsumed 01 approval for this lexeme/status'); END;

CREATE TRIGGER trg_reg_event
AFTER UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
BEGIN
  INSERT INTO id_registry_events(word_id,action,previous_status,new_status,actor,task_id,reason,ts)
  SELECT NEW.lexeme_id,'register',OLD.registry_status,NEW.registry_status,
         a.actor,a.task_id,COALESCE(a.reason,''),datetime('now')
  FROM registry_approvals a
  WHERE a.lexeme_id=NEW.lexeme_id AND a.target_status=NEW.registry_status AND a.consumed_at IS NULL;
  UPDATE registry_approvals SET consumed_at=datetime('now')
  WHERE approval_id = (SELECT MIN(approval_id) FROM registry_approvals
                       WHERE lexeme_id=NEW.lexeme_id AND target_status=NEW.registry_status AND consumed_at IS NULL);
END;

CREATE TABLE asset_file (sha256 TEXT PRIMARY KEY, file_format TEXT NOT NULL, bytes INTEGER NOT NULL);
CREATE TABLE assets (
  asset_id TEXT PRIMARY KEY,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL, sha256 TEXT NOT NULL REFERENCES asset_file(sha256),
  version INTEGER NOT NULL DEFAULT 1,
  verdict TEXT NOT NULL CHECK (verdict='PASS'),
  verification_status TEXT NOT NULL CHECK (verification_status='verified'),
  UNIQUE(sense_id, asset_type, version)
);
CREATE TABLE asset_quarantine (
  original_asset_id TEXT PRIMARY KEY, sha256 TEXT, reason TEXT NOT NULL,
  quarantine_status TEXT NOT NULL CHECK (quarantine_status='UNVERIFIABLE')
);
CREATE TABLE asset_ingest_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL, sense_id TEXT NOT NULL,
  asset_type TEXT NOT NULL, sha256 TEXT, version INTEGER, asset_id TEXT,
  result TEXT NOT NULL CHECK (result IN ('inserted','reused','rejected','quarantined')),
  reason TEXT DEFAULT '',
  UNIQUE(task_id, sense_id, asset_type, sha256, version)
);

CREATE TRIGGER trg_asset_file_no_quarantined_sha
BEFORE INSERT ON asset_file
WHEN NEW.sha256 IN (SELECT sha256 FROM asset_quarantine WHERE sha256 IS NOT NULL)
BEGIN SELECT RAISE(ABORT,'sha256 belongs to a quarantined asset'); END;

CREATE TRIGGER trg_assets_retarget_guard
BEFORE UPDATE OF sense_id, asset_type, sha256, version ON assets
BEGIN SELECT RAISE(ABORT,'asset identity columns are immutable'); END;

CREATE TABLE lexeme_variants (
  variant_lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  canonical_lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  PRIMARY KEY (variant_lexeme_id, canonical_lexeme_id),
  UNIQUE (variant_lexeme_id), CHECK (variant_lexeme_id <> canonical_lexeme_id)
);
CREATE TRIGGER trg_variant_lang_ins BEFORE INSERT ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id=NEW.variant_lexeme_id)
  <> (SELECT lang FROM lexemes WHERE lexeme_id=NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT,'variant lang mismatch'); END;
CREATE TRIGGER trg_variant_lang_upd BEFORE UPDATE ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id=NEW.variant_lexeme_id)
  <> (SELECT lang FROM lexemes WHERE lexeme_id=NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT,'variant lang mismatch (update)'); END;
"""


def attempt(label, fn):
    try:
        fn()
        RES["tests"].append([label, "ALLOWED"])
    except sqlite3.Error as e:
        RES["tests"].append([label, f"REJECTED: {e}"])


c = sqlite3.connect(":memory:")
c.executescript(SCHEMA)
c.executemany("INSERT INTO lexemes(lexeme_id,normalized,lang,registry_status) VALUES (?,?,?,?)",
              [(1, "bank", "en", "registered"), (2, "prov", "en", "provisional"),
               (3, "bonjour", "fr", "registered")])
c.execute("INSERT INTO senses VALUES ('W000001-S01',1,1,'active')")
c.execute("INSERT INTO senses VALUES ('W000002-S01',2,1,'active')")

# A) 审批一次性消费
attempt("A1 无审批直接提升", lambda: c.execute("UPDATE lexemes SET registry_status='registered' WHERE lexeme_id=2"))
c.execute("INSERT INTO registry_approvals(lexeme_id,target_status,actor,task_id,reason,created_at) "
          "VALUES (2,'registered','orchestrator','TASK-9','manual',datetime('now'))")
c.execute("UPDATE lexemes SET registry_status='registered' WHERE lexeme_id=2")
RES["tests"].append(["A2 有审批提升后事件", c.execute("SELECT word_id,actor,task_id FROM id_registry_events").fetchall()])
RES["tests"].append(["A3 审批已消费", c.execute("SELECT consumed_at IS NOT NULL FROM registry_approvals").fetchone()[0]])
attempt("A4 同审批二次使用", lambda: c.execute("UPDATE lexemes SET registry_status='provisional' WHERE lexeme_id=2"))

# B) 资产身份列不可改
c.execute("INSERT INTO asset_file VALUES ('sha1','jpg',100)")
c.execute("INSERT INTO assets VALUES ('A1','W000001-S01','real_photo','sha1',1,'PASS','verified')")
attempt("B1 改 sense_id", lambda: c.execute("UPDATE assets SET sense_id='W000002-S01' WHERE asset_id='A1'"))
attempt("B2 改 sha256", lambda: c.execute("UPDATE assets SET sha256='sha2' WHERE asset_id='A1'"))
attempt("B3 改 version", lambda: c.execute("UPDATE assets SET version=2 WHERE asset_id='A1'"))

# C) 隔离 sha 禁止再入库 + 日志保留 quarantined
c.execute("INSERT INTO asset_quarantine(original_asset_id,sha256,reason,quarantine_status) "
          "VALUES ('ASSET-W32925-01-CARD','sha-ghost','missing_file','UNVERIFIABLE')")
attempt("C1 隔离内容重新入 asset_file", lambda: c.execute("INSERT INTO asset_file VALUES ('sha-ghost','png',10)"))
attempt("C2 隔离内容直接写 assets(无 file)", lambda: c.execute(
    "INSERT INTO assets VALUES ('A9','W000001-S01','programmatic_card','sha-ghost',9,'PASS','verified')"))
c.execute("INSERT INTO asset_ingest_log(task_id,sense_id,asset_type,sha256,version,asset_id,result,reason) "
          "VALUES ('T-OLD','W000001-S01','programmatic_card','sha-ghost',1,'ASSET-W32925-01-CARD','quarantined','missing_file')")
RES["tests"].append(["C3 quarantined 日志可写", c.execute("SELECT result,asset_id FROM asset_ingest_log").fetchall()])
attempt("C4 同键重放", lambda: c.execute(
    "INSERT INTO asset_ingest_log(task_id,sense_id,asset_type,sha256,version,asset_id,result,reason) "
    "VALUES ('T-OLD','W000001-S01','programmatic_card','sha-ghost',1,'ASSET-NEW','inserted','')"))

# D) 变体 UPDATE 跨语言
c.execute("INSERT INTO lexeme_variants VALUES (1,2)" if False else "INSERT INTO lexeme_variants VALUES (2,1)")
attempt("D1 UPDATE 改成跨语言", lambda: c.execute("UPDATE lexeme_variants SET canonical_lexeme_id=3 WHERE variant_lexeme_id=2"))

for name, res in RES["tests"]:
    print(f"{name:34s} -> {res}")
json.dump(RES, open(os.path.join(LAB, "result_v341.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
