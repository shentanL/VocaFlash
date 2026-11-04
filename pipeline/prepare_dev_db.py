# -*- coding: utf-8 -*-
"""准备隔离开发库：克隆生产库 → 建资产侧 schema → 对 11,809 词做确定性身份回填。

只写 pipeline/dev.db，绝不接触生产库（源库以 mode=ro 打开 + sqlite3.backup()）。
"""
import hashlib
import json
import os
import re
import sqlite3
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPE = os.path.join(ROOT, "pipeline")
DEV = os.path.join(PIPE, "dev.db")
PROD = os.path.join(ROOT, "backend", "vocabflash.db")
NORM = "norm-v1-nfkc-casefold"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS lexemes (
  lexeme_id INTEGER PRIMARY KEY AUTOINCREMENT,
  normalized TEXT NOT NULL, lang TEXT NOT NULL,
  display_form TEXT NOT NULL, first_record_id INTEGER NOT NULL,
  has_proper_noun INTEGER NOT NULL DEFAULT 0, norm_version TEXT NOT NULL,
  registry_status TEXT NOT NULL DEFAULT 'provisional'
                  CHECK (registry_status IN ('provisional','registered')),
  registered_at TEXT, first_seen TEXT NOT NULL,
  UNIQUE(normalized, lang)
);
CREATE TABLE IF NOT EXISTS word_lexeme (
  record_id INTEGER PRIMARY KEY REFERENCES words(id),
  word_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id)
);
CREATE TABLE IF NOT EXISTS senses (
  sense_id TEXT PRIMARY KEY,
  word_id INTEGER NOT NULL REFERENCES lexemes(lexeme_id),
  record_id INTEGER REFERENCES words(id),
  sense_seq INTEGER NOT NULL,
  part_of_speech TEXT DEFAULT '', pos_tags TEXT DEFAULT '[]',
  definition_full TEXT NOT NULL, definition_zh TEXT DEFAULT '',
  semantic_type TEXT, photoability TEXT,
  evidence_status TEXT DEFAULT 'inferred',
  identity_status TEXT NOT NULL DEFAULT 'UNKNOWN',
  status TEXT NOT NULL DEFAULT 'active',
  origin TEXT NOT NULL DEFAULT 'legacy_per_record',
  created_at TEXT NOT NULL,
  UNIQUE(word_id, sense_seq)
);
CREATE TABLE IF NOT EXISTS sense_records (
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  record_id INTEGER NOT NULL REFERENCES words(id),
  relation TEXT NOT NULL DEFAULT 'source',
  PRIMARY KEY (sense_id, record_id)
);
CREATE TABLE IF NOT EXISTS asset_file (
  sha256 TEXT PRIMARY KEY, file_format TEXT NOT NULL,
  bytes INTEGER NOT NULL, width INTEGER DEFAULT 0, height INTEGER DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS asset_file_path (
  sha256 TEXT NOT NULL REFERENCES asset_file(sha256),
  file_path TEXT NOT NULL,
  source_record_id INTEGER,
  is_canonical INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (sha256, file_path)
);
CREATE TABLE IF NOT EXISTS asset_candidates (
  candidate_id TEXT PRIMARY KEY,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL CHECK (asset_type IN ('real_photo','programmatic_card','ai_generated')),
  sha256 TEXT, file_path TEXT, bytes INTEGER, width INTEGER DEFAULT 0, height INTEGER DEFAULT 0,
  version_intent INTEGER NOT NULL DEFAULT 1,
  payload_json TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'pending'
         CHECK (status IN ('pending','audited','consumed','rejected','blocked')),
  verdict TEXT, verdict_by TEXT, verdict_at TEXT, verdict_reason TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
  asset_id TEXT PRIMARY KEY,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  asset_type TEXT NOT NULL CHECK (asset_type IN ('real_photo','programmatic_card','ai_generated')),
  sha256 TEXT NOT NULL REFERENCES asset_file(sha256),
  version INTEGER NOT NULL DEFAULT 1,
  verdict TEXT NOT NULL CHECK (verdict='PASS'),
  verification_status TEXT NOT NULL CHECK (verification_status='verified'),
  verdict_by TEXT NOT NULL CHECK (length(verdict_by)>0),
  verdict_at TEXT NOT NULL, verdict_reason TEXT DEFAULT '',
  created_at TEXT NOT NULL,
  UNIQUE(sense_id, asset_type, version)
);
CREATE TABLE IF NOT EXISTS assets_real_photo (
  asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id),
  source_url TEXT NOT NULL, source_site TEXT DEFAULT '',
  license_name TEXT DEFAULT '', license_url TEXT DEFAULT '',
  license_status TEXT CHECK (license_status IN ('license_confirmed','license_inferred','license_unconfirmed')),
  attribution_required INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS assets_card (
  asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id),
  spec_version TEXT NOT NULL, card_spec_json TEXT NOT NULL,
  font_license TEXT DEFAULT 'system', display_truncated INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS assets_ai (
  asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id),
  model TEXT NOT NULL, generation_task_id TEXT NOT NULL,
  prompt_en_used TEXT DEFAULT '', negative_prompt_used TEXT DEFAULT '',
  seed INTEGER, fallback_reason TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS asset_ingest_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL, sense_id TEXT NOT NULL,
  asset_type TEXT NOT NULL, sha256 TEXT, version INTEGER, asset_id TEXT,
  result TEXT NOT NULL CHECK (result IN ('inserted','reused','rejected','quarantined')),
  reason TEXT DEFAULT '', ingested_at TEXT NOT NULL,
  UNIQUE(task_id, sense_id, asset_type, sha256, version)
);
CREATE TABLE IF NOT EXISTS id_registry_events (
  event_id INTEGER PRIMARY KEY AUTOINCREMENT,
  word_id INTEGER NOT NULL, action TEXT NOT NULL,
  previous_status TEXT, new_status TEXT NOT NULL,
  actor TEXT NOT NULL, task_id TEXT NOT NULL, reason TEXT DEFAULT '', ts TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS task_state (
  task_id TEXT PRIMARY KEY, batch_id TEXT, agent_id TEXT, stage TEXT,
  status TEXT NOT NULL, payload_json TEXT DEFAULT '{}', updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS batch_reports (
  batch_id TEXT PRIMARY KEY, report_json TEXT NOT NULL, generated_at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS trg_assets_pass_only BEFORE INSERT ON assets
WHEN NEW.verdict IS NOT 'PASS' OR NEW.verification_status IS NOT 'verified' OR NEW.verdict_by=''
BEGIN SELECT RAISE(ABORT,'asset must be PASS + verified + attributed'); END;
CREATE TRIGGER IF NOT EXISTS trg_assets_retarget BEFORE UPDATE OF sense_id, asset_type, sha256, version ON assets
BEGIN SELECT RAISE(ABORT,'asset identity columns are immutable'); END;
CREATE TRIGGER IF NOT EXISTS trg_events_append_only_upd BEFORE UPDATE ON id_registry_events
BEGIN SELECT RAISE(ABORT,'events append-only'); END;
CREATE TRIGGER IF NOT EXISTS trg_events_append_only_del BEFORE DELETE ON id_registry_events
BEGIN SELECT RAISE(ABORT,'events append-only'); END;
CREATE VIEW IF NOT EXISTS assets_full AS
SELECT a.asset_id, a.sense_id, s.word_id, s.sense_seq, a.asset_type, a.sha256,
       a.version, a.verdict, a.verification_status,
       l.normalized, l.lang, l.registry_status, s.status AS sense_status
FROM assets a JOIN senses s ON s.sense_id=a.sense_id JOIN lexemes l ON l.lexeme_id=s.word_id;
"""


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", (s or "").strip())
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("`", "'")
    s = re.sub(r"\s+", " ", s)
    return s.casefold()


def main():
    os.makedirs(PIPE, exist_ok=True)
    if os.path.exists(DEV):
        os.remove(DEV)
    s = sqlite3.connect(f"file:{PROD}?mode=ro", uri=True)
    d = sqlite3.connect(DEV)
    with d:
        s.backup(d)
    s.close()
    d.close()
    print("克隆完成:", DEV, os.path.getsize(DEV), "B")

    c = sqlite3.connect(DEV)
    c.execute("PRAGMA foreign_keys=OFF")
    c.executescript(SCHEMA)
    c.execute("PRAGMA foreign_keys=ON")

    # ---- 两层 staging ----
    rows = c.execute("SELECT id, deck_id, word, meaning FROM words").fetchall()
    l1 = []
    for rid, deck, w, m in rows:
        l1.append((rid, normalize(w), w, "en", 1 if re.match(r"^[A-Z]", w) else 0, deck))
    groups = {}
    for rid, n, disp, lang, proper, deck in l1:
        k = (n, lang)
        cur = groups.get(k)
        if cur is None:
            groups[k] = {"first": rid, "display": disp, "proper": proper}
        else:
            cur["proper"] = max(cur["proper"], proper)
            if rid < cur["first"]:
                cur["first"], cur["display"] = rid, disp
    keys = sorted(groups, key=lambda k: (k[0], k[1]))
    lex_id = {k: i + 1 for i, k in enumerate(keys)}
    now = "2026-11-04T18:30:00+08:00"

    with c:
        c.executemany(
            "INSERT INTO lexemes(lexeme_id,normalized,lang,display_form,first_record_id,"
            "has_proper_noun,norm_version,registry_status,registered_at,first_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            [(lex_id[k], k[0], k[1], groups[k]["display"], groups[k]["first"],
              groups[k]["proper"], NORM, "registered", now, now) for k in keys])
        c.executemany("INSERT INTO word_lexeme(record_id,word_id) VALUES (?,?)",
                      [(rid, lex_id[(n, lang)]) for rid, n, _, lang, _, _ in l1])
        # senses：词形内按 (deck, record) 编号
        per = {}
        for rid, n, disp, lang, proper, deck in l1:
            per.setdefault(lex_id[(n, lang)], []).append((deck, rid))
        sense_rows, map_rows = [], []
        for lid, recs in per.items():
            for seq, (deck, rid) in enumerate(sorted(recs), start=1):
                sid = f"W{lid:06d}-S{seq:02d}"
                meaning = next(m for r, d2, w, m in rows if r == rid)
                sense_rows.append((sid, lid, rid, seq, "", "[]", meaning or "", meaning or "",
                                   None, "unknown", "inferred", "UNKNOWN", "active",
                                   "legacy_per_record", now))
                map_rows.append((sid, rid))
        c.executemany("INSERT INTO senses(sense_id,word_id,record_id,sense_seq,part_of_speech,"
                      "pos_tags,definition_full,definition_zh,semantic_type,photoability,"
                      "evidence_status,identity_status,status,origin,created_at) "
                      "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", sense_rows)
        c.executemany("INSERT INTO sense_records(sense_id,record_id) VALUES (?,?)", map_rows)
        c.executemany("INSERT INTO id_registry_events(word_id,action,previous_status,new_status,"
                      "actor,task_id,reason,ts) VALUES (?,?,?,?,?,?,?,?)",
                      [(lex_id[k], "register", None, "registered", "orchestrator",
                        "4C1-MIGRATION", "bulk registration per B1.3", now) for k in keys])

    # 校验和
    triples = sorted(c.execute("SELECT record_id, word_id, sense_id FROM senses").fetchall())
    chk = hashlib.sha256("\n".join(f"{r}:{w}:{s}" for r, w, s in triples).encode()).hexdigest()
    wl = sorted(c.execute("SELECT record_id, word_id FROM word_lexeme").fetchall())
    wlchk = hashlib.sha256("\n".join(f"{r}:{w}" for r, w in wl).encode()).hexdigest()
    print("lexemes:", c.execute("SELECT COUNT(*) FROM lexemes").fetchone()[0],
          "| word_lexeme:", c.execute("SELECT COUNT(*) FROM word_lexeme").fetchone()[0],
          "| senses:", c.execute("SELECT COUNT(*) FROM senses").fetchone()[0],
          "| events:", c.execute("SELECT COUNT(*) FROM id_registry_events").fetchone()[0])
    print("mapping_checksum:", chk)
    print("word_lexeme_checksum:", wlchk)
    print("fk_check:", c.execute("PRAGMA foreign_key_check").fetchall()[:3])
    c.close()
    json.dump({"mapping_checksum": chk, "word_lexeme_checksum": wlchk,
               "lexemes": len(keys), "senses": len(triples)},
              open(os.path.join(PIPE, "dev_identity.json"), "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
