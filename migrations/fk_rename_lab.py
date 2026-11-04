# -*- coding: utf-8 -*-
"""SQLite rename / FOREIGN KEY 行为实验台（独立临时库，绝不接触项目数据库）。

目的：在 4C′-1 迁移前实测
  1) PRAGMA foreign_keys 在事务内是否 no-op
  2) ALTER TABLE ... RENAME 对子表外键引用的影响（legacy_alter_table ON/OFF）
  3) 重建表（create-copy-drop-rename）方案的外键完整性
  4) 失败回滚是否完整
"""
import json
import os
import sqlite3
import sys
import tempfile

LAB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "fklab")
os.makedirs(LAB_DIR, exist_ok=True)
DB = os.path.join(LAB_DIR, "fklab.db")
if os.path.exists(DB):
    os.remove(DB)

SCHEMA = """
CREATE TABLE senses (sense_id TEXT PRIMARY KEY, word_id INTEGER NOT NULL, meaning TEXT);
CREATE TABLE assets (
  asset_id TEXT PRIMARY KEY,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  sha256 TEXT NOT NULL,
  verdict TEXT CHECK (verdict IN ('PASS','REVISE','REJECT')),
  verification_status TEXT CHECK (verification_status IN ('verified','not_verified')),
  UNIQUE(sense_id, sha256)
);
CREATE TABLE assets_card (asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id), spec TEXT);
CREATE TABLE asset_ingest_log (id INTEGER PRIMARY KEY AUTOINCREMENT,
  sense_id TEXT NOT NULL, sha256 TEXT NOT NULL, asset_id TEXT NOT NULL,
  UNIQUE(sense_id, sha256));
CREATE TABLE sense_records (sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  record_id INTEGER NOT NULL, PRIMARY KEY(sense_id, record_id));
CREATE TRIGGER trg_guard BEFORE INSERT ON assets
WHEN NOT (NEW.verdict='PASS' AND NEW.verification_status='verified')
BEGIN SELECT RAISE(ABORT, 'not PASS+verified'); END;
"""

out = {"sqlite": sqlite3.sqlite_version, "steps": []}


def fresh():
    if os.path.exists(DB):
        os.remove(DB)
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    c.execute("INSERT INTO senses VALUES ('S1', 1, 'n. 测试')")
    c.execute("""INSERT INTO assets VALUES ('A1','S1','sha1','PASS','verified')""")
    c.execute("INSERT INTO assets_card VALUES ('A1','spec1')")
    c.execute("INSERT INTO asset_ingest_log (sense_id,sha256,asset_id) VALUES ('S1','sha1','A1')")
    c.execute("INSERT INTO sense_records VALUES ('S1', 100)")
    c.commit()
    return c


def fk_list(c):
    return {t: [tuple(r) for r in c.execute(f'PRAGMA foreign_key_list("{t}")')]
            for t in ("assets", "assets_card", "asset_ingest_log", "sense_records")}


def snapshot(c):
    return {
        "tables": [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")],
        "fk": fk_list(c),
        "fk_check": c.execute("PRAGMA foreign_key_check").fetchall(),
        "triggers": [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'")],
    }


# ---------- 实验 1：PRAGMA foreign_keys 在事务内是否 no-op ----------
c = fresh()
c.execute("PRAGMA foreign_keys=ON")
before = c.execute("PRAGMA foreign_keys").fetchone()[0]
c.execute("BEGIN")
c.execute("PRAGMA foreign_keys=OFF")          # 期望：事务内 no-op
inside = c.execute("PRAGMA foreign_keys").fetchone()[0]
try:
    c.execute("INSERT INTO assets_card VALUES ('GHOST','x')")   # 违反 FK
    fk_blocked = False
    c.rollback()
except sqlite3.IntegrityError:
    fk_blocked = True
    c.rollback()
after = c.execute("PRAGMA foreign_keys").fetchone()[0]
out["steps"].append({"exp": "pragma_in_txn", "before": before, "inside": inside,
                     "after": after, "fk_blocked_inside_txn": fk_blocked})
c.close()

# ---------- 实验 2：RENAME 父表（legacy_alter_table 默认 OFF） ----------
c = fresh()
c.execute("PRAGMA foreign_keys=ON")
c.execute("ALTER TABLE senses RENAME TO senses_old")
out["steps"].append({"exp": "rename_parent_default", "after_rename": snapshot(c)})
c.close()

# ---------- 实验 3：RENAME 父表（legacy_alter_table=ON） ----------
c = fresh()
c.execute("PRAGMA legacy_alter_table=ON")
c.execute("ALTER TABLE senses RENAME TO senses_old2")
out["steps"].append({"exp": "rename_parent_legacy_on", "after_rename": snapshot(c)})
c.close()

# ---------- 实验 4：重建方案（在单事务内 create-copy-drop-rename） ----------
c = fresh()
c.execute("PRAGMA foreign_keys=OFF")           # 事务外关闭
c.execute("BEGIN IMMEDIATE")
c.execute("""CREATE TABLE senses_v2 (
  sense_id TEXT PRIMARY KEY, word_id INTEGER NOT NULL, meaning TEXT,
  identity_status TEXT NOT NULL DEFAULT 'UNKNOWN')""")
c.execute("INSERT INTO senses_v2 (sense_id, word_id, meaning) SELECT sense_id, word_id, meaning FROM senses")
c.execute("ALTER TABLE senses RENAME TO senses_4b_tmp")
c.execute("ALTER TABLE senses_v2 RENAME TO senses")
c.execute("CREATE TABLE sense_records_v2 (sense_id TEXT NOT NULL REFERENCES senses(sense_id), record_id INTEGER NOT NULL, PRIMARY KEY (sense_id, record_id))")
c.execute("INSERT INTO sense_records_v2 SELECT sense_id, record_id FROM sense_records")
c.execute("DROP TABLE sense_records")
c.execute("ALTER TABLE sense_records_v2 RENAME TO sense_records")
snap_inside = snapshot(c)
c.commit()
snap_after = snapshot(c)
c.execute("PRAGMA foreign_keys=ON")            # 事务后恢复
final = {"fk_flag": c.execute("PRAGMA foreign_keys").fetchone()[0],
         "fk_check": c.execute("PRAGMA foreign_key_check").fetchall(),
         "assets_sense_still_valid": c.execute(
             "SELECT COUNT(*) FROM assets a JOIN senses s ON s.sense_id=a.sense_id").fetchone()[0],
         "sense_records_valid": c.execute(
             "SELECT COUNT(*) FROM sense_records r JOIN senses s ON s.sense_id=r.sense_id").fetchone()[0],
         "guard_trigger_alive": bool(c.execute(
             "SELECT 1 FROM sqlite_master WHERE type='trigger' AND name='trg_guard'").fetchone())}
out["steps"].append({"exp": "rebuild_in_txn", "inside": snap_inside, "after_commit": snap_after, "final": final})
c.close()

# ---------- 实验 5：失败回滚 ----------
c = fresh()
c.execute("PRAGMA foreign_keys=OFF")
c.execute("BEGIN IMMEDIATE")
c.execute("ALTER TABLE senses RENAME TO senses_tmp")
try:
    raise RuntimeError("模拟迁移中途失败")
except RuntimeError:
    c.rollback()
c.execute("PRAGMA foreign_keys=ON")
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
out["steps"].append({"exp": "rollback_after_failure", "tables": tables,
                     "fk_check": c.execute("PRAGMA foreign_key_check").fetchall(),
                     "rows": c.execute("SELECT COUNT(*) FROM senses").fetchone()[0]})
c.close()

print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
json.dump(out, open(os.path.join(LAB_DIR, "fklab_result.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=str)
