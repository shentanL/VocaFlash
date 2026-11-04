# -*- coding: utf-8 -*-
"""V3.4 新增约束的独立实验（B1 注册状态 / B2 隔离 / B5 只读视图 / B6 环检测）。

全部在内存库或 _work 下的临时库执行，不触碰项目数据库。
"""
import json
import os
import sqlite3

LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "v34lab")
os.makedirs(LAB, exist_ok=True)
RES = {"sqlite": sqlite3.sqlite_version, "tests": {}}

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE lexemes (
  lexeme_id INTEGER PRIMARY KEY AUTOINCREMENT,
  normalized TEXT NOT NULL,
  lang TEXT NOT NULL,
  display_form TEXT NOT NULL,
  first_record_id INTEGER NOT NULL,
  has_proper_noun INTEGER NOT NULL DEFAULT 0,
  norm_version TEXT NOT NULL,
  registry_status TEXT NOT NULL DEFAULT 'provisional'
                  CHECK (registry_status IN ('provisional','registered')),
  registered_at TEXT,
  first_seen TEXT NOT NULL,
  UNIQUE(normalized, lang)
);

CREATE TABLE registry_ctx (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  actor TEXT NOT NULL,
  task_id TEXT NOT NULL,
  reason TEXT DEFAULT ''
);

CREATE TABLE id_registry_events (
  event_id INTEGER PRIMARY KEY AUTOINCREMENT,
  word_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  action TEXT NOT NULL CHECK (action IN ('register','promote','demote','suspend')),
  previous_status TEXT,
  new_status TEXT NOT NULL,
  actor TEXT NOT NULL,
  task_id TEXT NOT NULL,
  reason TEXT DEFAULT '',
  ts TEXT NOT NULL
);

CREATE TRIGGER trg_reg_ctx_required
BEFORE UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
 AND NOT EXISTS (SELECT 1 FROM registry_ctx WHERE id = 1)
BEGIN SELECT RAISE(ABORT, 'registry change requires 01 context (actor/task_id)'); END;

CREATE TRIGGER trg_reg_event
AFTER UPDATE OF registry_status ON lexemes
WHEN NEW.registry_status <> OLD.registry_status
BEGIN
  INSERT INTO id_registry_events(word_id, action, previous_status, new_status, actor, task_id, reason, ts)
  SELECT NEW.lexeme_id,
         CASE NEW.registry_status WHEN 'registered' THEN 'register' ELSE 'demote' END,
         OLD.registry_status, NEW.registry_status,
         (SELECT actor FROM registry_ctx WHERE id = 1),
         (SELECT task_id FROM registry_ctx WHERE id = 1),
         COALESCE((SELECT reason FROM registry_ctx WHERE id = 1), ''),
         datetime('now');
END;

CREATE TRIGGER trg_events_append_only_upd BEFORE UPDATE ON id_registry_events
BEGIN SELECT RAISE(ABORT, 'id_registry_events is append-only'); END;
CREATE TRIGGER trg_events_append_only_del BEFORE DELETE ON id_registry_events
BEGIN SELECT RAISE(ABORT, 'id_registry_events is append-only'); END;

CREATE TABLE senses (
  sense_id TEXT PRIMARY KEY,
  word_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  sense_seq INTEGER NOT NULL,
  definition_full TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','merged','retired')),
  UNIQUE(word_id, sense_seq)
);

CREATE TABLE lexeme_variants (
  variant_lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  canonical_lexeme_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  variant_type TEXT NOT NULL,
  evidence_status TEXT NOT NULL DEFAULT 'inferred',
  PRIMARY KEY (variant_lexeme_id, canonical_lexeme_id),
  UNIQUE (variant_lexeme_id),
  CHECK (variant_lexeme_id <> canonical_lexeme_id)
);

CREATE TRIGGER trg_variant_same_lang
BEFORE INSERT ON lexeme_variants
WHEN (SELECT lang FROM lexemes WHERE lexeme_id = NEW.variant_lexeme_id)
   <> (SELECT lang FROM lexemes WHERE lexeme_id = NEW.canonical_lexeme_id)
BEGIN SELECT RAISE(ABORT, 'variant lang mismatch'); END;

CREATE TRIGGER trg_variant_no_cycle_ins
BEFORE INSERT ON lexeme_variants
BEGIN
  SELECT RAISE(ABORT, 'variant cycle detected') WHERE EXISTS (
    WITH RECURSIVE reach(id) AS (
      SELECT NEW.canonical_lexeme_id
      UNION
      SELECT v.canonical_lexeme_id FROM lexeme_variants v JOIN reach r ON v.variant_lexeme_id = r.id
    )
    SELECT 1 FROM reach WHERE id = NEW.variant_lexeme_id
  );
END;

CREATE TRIGGER trg_variant_no_cycle_upd
BEFORE UPDATE ON lexeme_variants
BEGIN
  SELECT RAISE(ABORT, 'variant cycle detected (update)') WHERE EXISTS (
    WITH RECURSIVE reach(id) AS (
      SELECT NEW.canonical_lexeme_id
      UNION
      SELECT v.canonical_lexeme_id FROM lexeme_variants v JOIN reach r ON v.variant_lexeme_id = r.id
      WHERE NOT (v.variant_lexeme_id = OLD.variant_lexeme_id AND v.canonical_lexeme_id = OLD.canonical_lexeme_id)
    )
    SELECT 1 FROM reach WHERE id = NEW.variant_lexeme_id
  );
END;

CREATE TABLE assets (
  asset_id TEXT PRIMARY KEY,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 1,
  verdict TEXT NOT NULL CHECK (verdict = 'PASS'),
  verification_status TEXT NOT NULL CHECK (verification_status = 'verified'),
  verdict_by TEXT NOT NULL CHECK (length(verdict_by) > 0),
  UNIQUE(sense_id, asset_type, version)
);

CREATE TRIGGER trg_assets_require_registered
BEFORE INSERT ON assets
WHEN (SELECT l.registry_status FROM senses s JOIN lexemes l ON l.lexeme_id = s.word_id
      WHERE s.sense_id = NEW.sense_id) IS NOT 'registered'
  OR (SELECT s.status FROM senses s WHERE s.sense_id = NEW.sense_id) IS NOT 'active'
BEGIN SELECT RAISE(ABORT, 'lexeme not registered or sense not active'); END;

CREATE VIEW assets_full AS
SELECT a.asset_id, a.sense_id, s.word_id AS word_id, l.normalized, l.lang,
       s.sense_seq, a.asset_type, a.sha256, a.version, a.verdict, a.verification_status
FROM assets a
JOIN senses s ON s.sense_id = a.sense_id
JOIN lexemes l ON l.lexeme_id = s.word_id;

CREATE TABLE asset_quarantine (
  original_asset_id TEXT PRIMARY KEY,
  original_sense_id TEXT,
  mapped_sense_id TEXT,
  original_verdict TEXT,
  original_verification_status TEXT,
  file_path TEXT,
  sha256 TEXT,
  payload_json TEXT,
  quarantine_status TEXT NOT NULL CHECK (quarantine_status = 'UNVERIFIABLE'),
  reason TEXT NOT NULL,
  evidence TEXT NOT NULL,
  quarantined_at TEXT NOT NULL
);
"""


def fresh():
    c = sqlite3.connect(":memory:")
    c.executescript(SCHEMA)
    c.executemany(
        "INSERT INTO lexemes(lexeme_id,normalized,lang,display_form,first_record_id,norm_version,registry_status,first_seen) "
        "VALUES (?,?,?,?,?,?,?,?)",
        [(1, "bank", "en", "bank", 1, "norm-v1-nfkc-casefold", "registered", "2026-11-04"),
         (2, "world-wide", "en", "world-wide", 2, "norm-v1-nfkc-casefold", "registered", "2026-11-04"),
         (3, "worldwide", "en", "worldwide", 3, "norm-v1-nfkc-casefold", "registered", "2026-11-04"),
         (4, "provisional-word", "en", "provisional-word", 4, "norm-v1-nfkc-casefold", "provisional", "2026-11-04")])
    c.executemany("INSERT INTO senses(sense_id,word_id,sense_seq,definition_full) VALUES (?,?,?,?)",
                  [("W000001-S01", 1, 1, "n. 银行"), ("W000002-S01", 2, 1, "adj. 遍及全球的"),
                   ("W000003-S01", 3, 1, "adj. worldwide"), ("W000004-S01", 4, 1, "n. 临时")])
    c.commit()
    return c


def attempt(label, fn):
    try:
        fn()
        return (label, "ALLOWED")
    except sqlite3.Error as e:
        return (label, f"REJECTED: {e}")


c = fresh()
t = []

# B1: 状态变更必须带 01 上下文；变更后自动产生事件；事件表不可改/删
t.append(attempt("B1-1 无 ctx 直接 promote",
                 lambda: c.execute("UPDATE lexemes SET registry_status='registered' WHERE lexeme_id=4")))
c.execute("INSERT INTO registry_ctx(id,actor,task_id,reason) VALUES (1,'orchestrator','TASK-REG-001','manual approval')")
c.execute("UPDATE lexemes SET registry_status='registered', registered_at=datetime('now') WHERE lexeme_id=4")
ev = c.execute("SELECT word_id,action,previous_status,new_status,actor,task_id FROM id_registry_events").fetchall()
t.append(("B1-2 promote 后事件", ev))
t.append(attempt("B1-3 改审计事件", lambda: c.execute("UPDATE id_registry_events SET actor='x' WHERE event_id=1")))
t.append(attempt("B1-4 删审计事件", lambda: c.execute("DELETE FROM id_registry_events WHERE event_id=1")))

# B1-5: 未注册词形不得入库正式资产
c.execute("UPDATE lexemes SET registry_status='provisional' WHERE lexeme_id=4")
t.append(attempt("B1-5 provisional 词形入库",
                 lambda: c.execute("INSERT INTO assets VALUES ('A-PROV','W000004-S01','programmatic_card','sha-p',1,'PASS','verified','auditor')")))

# B2: 隔离表只接受 UNVERIFIABLE
t.append(attempt("B2-1 隔离行状态非法",
                 lambda: c.execute("INSERT INTO asset_quarantine VALUES ('X','SENSE-W32925-1','W000003-S01','PASS','verified','fake.png','sha-f','{}','VERIFIED','missing_file','e','t')")))
c.execute("""INSERT INTO asset_quarantine
 (original_asset_id, original_sense_id, mapped_sense_id, original_verdict, original_verification_status,
  file_path, sha256, payload_json, quarantine_status, reason, evidence, quarantined_at)
 VALUES ('ASSET-W32925-01-CARD','SENSE-W32925-1','W000003-S01','PASS','verified',
         'migrations/_work/fake.png','3954f48f','{}','UNVERIFIABLE','missing_file',
         'os.path.exists=false','2026-11-04T18:00:00+08:00')""")
t.append(("B2-2 隔离行写入", c.execute("SELECT original_asset_id,mapped_sense_id,quarantine_status FROM asset_quarantine").fetchall()))
t.append(("B2-3 隔离行不在 assets", c.execute("SELECT COUNT(*) FROM assets WHERE asset_id='ASSET-W32925-01-CARD'").fetchone()[0] == 0))

# B5: 视图只读 + word_id 与 sense 归属一致
c.execute("INSERT INTO assets VALUES ('A1','W000001-S01','programmatic_card','sha1',1,'PASS','verified','auditor')")
c.execute("INSERT INTO assets VALUES ('A2','W000003-S01','real_photo','sha2',1,'PASS','verified','auditor')")
t.append(("B5-1 视图行", c.execute("SELECT asset_id,word_id,normalized,lang FROM assets_full ORDER BY asset_id").fetchall()))
t.append(("B5-2 word_id 与 senses 一致",
          c.execute("SELECT COUNT(*) FROM assets_full v JOIN senses s ON s.sense_id=v.sense_id WHERE v.word_id<>s.word_id").fetchone()[0] == 0))
t.append(attempt("B5-3 向视图写入",
                 lambda: c.execute("INSERT INTO assets_full(asset_id) VALUES ('X')")))

# B6: 环检测
t.append(attempt("B6-1 A→B 正常", lambda: c.execute("INSERT INTO lexeme_variants VALUES (2,3,'hyphen','inferred')")))
t.append(attempt("B6-2 B→C 链式正常", lambda: c.execute(
    "INSERT INTO lexemes(lexeme_id,normalized,lang,display_form,first_record_id,norm_version,registry_status,first_seen) "
    "VALUES (5,'world-wide-2','en','x',5,'v','registered','2026-11-04')")))
t.append(("B6-3 自关联", attempt("self", lambda: c.execute("INSERT INTO lexeme_variants VALUES (2,2,'hyphen','inferred')"))))
t.append(("B6-4 C→A 形成环", attempt("cycle", lambda: c.execute("INSERT INTO lexeme_variants VALUES (3,2,'hyphen','inferred')"))))
# B6-5 用 UPDATE 造环：现有 2→3，再加 5→2，然后把 5→2 改成 3→2（形成 2→3→2）
c.execute("INSERT INTO lexeme_variants VALUES (5,2,'hyphen','inferred')")
t.append(("B6-5a UPDATE 造环", attempt("update-cycle",
                                       lambda: c.execute("UPDATE lexeme_variants SET variant_lexeme_id=3, canonical_lexeme_id=2 WHERE variant_lexeme_id=5"))))
t.append(("B6-5b UPDATE 合法改挂", attempt("update-ok",
                                           lambda: c.execute("UPDATE lexeme_variants SET canonical_lexeme_id=3 WHERE variant_lexeme_id=5"))))
t.append(("B6-5c 改后无环", c.execute("SELECT COUNT(*) FROM lexeme_variants").fetchone()[0]))

# 跨语言
c.execute("INSERT INTO lexemes(lexeme_id,normalized,lang,display_form,first_record_id,norm_version,registry_status,first_seen) "
          "VALUES (6,'bonjour','fr','bonjour',6,'v','registered','2026-11-04')")
t.append(("B6-6 跨语言变体", attempt("lang", lambda: c.execute("INSERT INTO lexeme_variants VALUES (6,3,'case','inferred')"))))

RES["tests"] = [{"name": x[0], "result": x[1] if not isinstance(x[1], bool) else ("TRUE" if x[1] else "FALSE")}
                for x in t]
for x in RES["tests"]:
    print(f"{x['name']:28s} -> {x['result']}")
json.dump(RES, open(os.path.join(LAB, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
