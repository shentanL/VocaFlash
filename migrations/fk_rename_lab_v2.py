# -*- coding: utf-8 -*-
"""SQLite rename / FK 实验台 v2（回应 06 审查：补 2×2 因子、触发器/索引/序列副作用、进程被杀回滚）。

独立临时库，绝不接触项目数据库。
"""
import json
import os
import signal
import sqlite3
import subprocess
import sys
import time

LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "fklab_v2")
os.makedirs(LAB, exist_ok=True)
DB = os.path.join(LAB, "lab.db")
out = {"sqlite": sqlite3.sqlite_version, "py": sys.version.split()[0], "experiments": {}}

SCHEMA = """
CREATE TABLE senses (sense_id TEXT PRIMARY KEY, word_id INTEGER NOT NULL, meaning TEXT);
CREATE INDEX idx_senses_word ON senses(word_id);
CREATE TABLE assets (
  asset_id TEXT PRIMARY KEY,
  word_id INTEGER NOT NULL,
  sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  sha256 TEXT NOT NULL,
  verdict TEXT, verification_status TEXT
);
CREATE INDEX idx_assets_sense ON assets(sense_id);
CREATE TABLE assets_card (asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id), spec TEXT);
CREATE TABLE sense_records (sense_id TEXT NOT NULL REFERENCES senses(sense_id),
  record_id INTEGER NOT NULL, PRIMARY KEY(sense_id, record_id));
CREATE TABLE asset_ingest_log (id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT, sense_id TEXT, sha256 TEXT, UNIQUE(task_id, sense_id, sha256));
CREATE TRIGGER trg_card_guard BEFORE INSERT ON assets_card
WHEN (SELECT 1 FROM assets WHERE asset_id = NEW.asset_id) IS NULL
BEGIN SELECT RAISE(ABORT,'no parent asset'); END;
"""


def fresh():
    for suf in ("", "-wal", "-shm"):
        p = DB + suf
        if os.path.exists(p):
            os.remove(p)
    c = sqlite3.connect(DB)
    c.executescript(SCHEMA)
    c.execute("INSERT INTO senses VALUES ('S1', 1, 'n. 测试')")
    c.execute("INSERT INTO assets VALUES ('A1', 1, 'S1', 'sha1', 'PASS', 'verified')")
    c.execute("INSERT INTO assets_card VALUES ('A1', 'spec1')")
    c.execute("INSERT INTO sense_records VALUES ('S1', 100)")
    c.execute("INSERT INTO asset_ingest_log (task_id,sense_id,sha256) VALUES ('T1','S1','sha1')")
    c.commit()
    return c


# ---------- 实验 A：2×2 因子（legacy_alter_table × foreign_keys） ----------
fact = []
for fk in (0, 1):
    for legacy in (0, 1):
        c = fresh()
        c.execute(f"PRAGMA foreign_keys={fk}")
        c.execute(f"PRAGMA legacy_alter_table={legacy}")
        c.execute("ALTER TABLE senses RENAME TO senses_old")
        target = c.execute("PRAGMA foreign_key_list('assets')").fetchone()[2]
        viol = len(c.execute("PRAGMA foreign_key_check").fetchall())
        fact.append({"foreign_keys": fk, "legacy_alter_table": legacy,
                     "assets_fk_target": target, "fk_check_violations": viol})
        c.close()
out["experiments"]["A_factorial"] = fact

# ---------- 实验 B：rename 后触发体与索引的副作用 ----------
c = fresh()
c.execute("PRAGMA foreign_keys=ON")
c.execute("ALTER TABLE assets RENAME TO assets_4b_tmp")
trig = c.execute("SELECT sql FROM sqlite_master WHERE name='trg_card_guard'").fetchone()[0]
idx = [r[1] for r in c.execute("PRAGMA index_list('assets_card')")]
out["experiments"]["B_side_effects"] = {
    "trigger_body": trig.replace("\n", " ")[:200],
    "trigger_references_tmp": "assets_4b_tmp" in trig,
    "indexes_after_rename": idx,
    "sqlite_sequence_rows": c.execute("SELECT name, seq FROM sqlite_sequence").fetchall(),
}
# 同名索引冲突验证
try:
    c.execute("CREATE INDEX idx_assets_sense ON assets_4b_tmp(sense_id)")
    out["experiments"]["B_side_effects"]["recreate_same_index"] = "allowed"
except sqlite3.OperationalError as e:
    out["experiments"]["B_side_effects"]["recreate_same_index"] = f"ERROR: {e}"
c.close()

# ---------- 实验 C：值级重映射缺失 → 悬挂（FK 关闭时） ----------
c = fresh()
c.execute("PRAGMA foreign_keys=OFF")
c.execute("BEGIN")
c.execute("CREATE TABLE senses_new (sense_id TEXT PRIMARY KEY, word_id INTEGER)")
c.execute("INSERT INTO senses_new VALUES ('W000003-S01', 3)")
c.execute("ALTER TABLE senses RENAME TO senses_4b_tmp")
c.execute("ALTER TABLE senses_new RENAME TO senses")
# 照字面 INSERT SELECT 旧值 → 新 senses 里不存在
c.execute("INSERT INTO assets (asset_id, word_id, sense_id, sha256) VALUES ('A_old', 32925, 'SENSE-W32925-1', 'shaX')")
out["experiments"]["C_value_remap"] = {
    "assets_fk_target_after": c.execute("PRAGMA foreign_key_list('assets')").fetchone()[2],
    "dangling_assets": c.execute(
        "SELECT COUNT(*) FROM assets a LEFT JOIN senses s USING(sense_id) WHERE s.sense_id IS NULL").fetchone()[0],
    "fk_check": [list(r) for r in c.execute("PRAGMA foreign_key_check").fetchall()],
}
c.rollback()
c.close()

# ---------- 实验 D：正确顺序（先 rename 旧表，再建子表） ----------
c = fresh()
c.execute("PRAGMA foreign_keys=OFF")
c.execute("BEGIN")
c.execute("CREATE TABLE senses_new (sense_id TEXT PRIMARY KEY, word_id INTEGER)")
c.execute("INSERT INTO senses_new VALUES ('W000003-S01', 3)")
c.execute("ALTER TABLE senses RENAME TO senses_4b_tmp")
c.execute("ALTER TABLE senses_new RENAME TO senses")
# 先删旧子表，再建新子表（此时 REFERENCES senses 指向最终名）
# 陷阱：DROP 被触发器引用的表会让后续 RENAME 失败 → 必须先删触发器再重建
c.execute(
    "CREATE TABLE assets_new (asset_id TEXT PRIMARY KEY, word_id INTEGER, "
    "sense_id TEXT NOT NULL REFERENCES senses(sense_id), sha256 TEXT NOT NULL)")
c.execute("DROP TABLE assets")
trigger_error = None
try:
    c.execute("ALTER TABLE assets_new RENAME TO assets")
except sqlite3.OperationalError as e:
    trigger_error = str(e)
c.execute("DROP TRIGGER IF EXISTS trg_card_guard")
c.execute("ALTER TABLE assets_new RENAME TO assets")
c.execute("""CREATE TRIGGER trg_card_guard BEFORE INSERT ON assets_card
WHEN (SELECT 1 FROM assets WHERE asset_id = NEW.asset_id) IS NULL
BEGIN SELECT RAISE(ABORT,'no parent asset'); END;""")
fk_target = c.execute("PRAGMA foreign_key_list('assets')").fetchone()[2]
viol = [list(r) for r in c.execute("PRAGMA foreign_key_check").fetchall()]
c.execute("PRAGMA foreign_keys=ON")
out["experiments"]["D_correct_order"] = {"trigger_error_without_drop": trigger_error,
                                         "assets_fk_target": fk_target, "fk_check_inside_txn": viol,
                                         "assets_rows": c.execute("SELECT COUNT(*) FROM assets").fetchone()[0]}
c.commit()
c.close()

# ---------- 实验 E：进程被杀（真 SIGKILL）后的库状态 ----------
_tmp = fresh()
_tmp.close()
del _tmp
worker = os.path.join(LAB, "worker.py")
worker_src = (
    "import sqlite3, time\n"
    "c = sqlite3.connect(r'{db}')\n"
    "c.execute('PRAGMA foreign_keys=OFF')\n"
    "c.execute('BEGIN IMMEDIATE')\n"
    "c.execute('ALTER TABLE senses RENAME TO senses_killed')\n"
    "c.execute(\"INSERT INTO senses_killed VALUES ('S9',9,'x')\")\n"
    "print('READY', flush=True)\n"
    "time.sleep(30)\n"
).format(db=DB)
open(worker, "w", encoding="utf-8").write(worker_src)
p = subprocess.Popen([sys.executable, worker], stdout=subprocess.PIPE, text=True)
ready = p.stdout.readline().strip()
time.sleep(0.5)
p.kill()
p.wait(timeout=10)
c = sqlite3.connect(DB)
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
rows = c.execute("SELECT COUNT(*) FROM senses").fetchone()[0] if "senses" in tables else None
out["experiments"]["E_process_kill"] = {"worker_said": ready, "returncode": p.returncode,
                                        "tables": tables, "senses_rows": rows,
                                        "fk_check": [list(r) for r in c.execute("PRAGMA foreign_key_check").fetchall()]}
c.close()

# ---------- 实验 F：备份恢复（V14 的实证） ----------
c = fresh()
backup = os.path.join(LAB, "backup.db")
if os.path.exists(backup):
    os.remove(backup)
dst = sqlite3.connect(backup)
c.backup(dst)
dst.close()
c.execute("DELETE FROM assets")
c.commit()
restored = sqlite3.connect(backup)
out["experiments"]["F_restore"] = {
    "backup_rows": restored.execute("SELECT COUNT(*) FROM assets").fetchone()[0],
    "backup_integrity": restored.execute("PRAGMA integrity_check").fetchone()[0],
    "source_after_delete": c.execute("SELECT COUNT(*) FROM assets").fetchone()[0],
}
restored.close()
c.close()

print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open(os.path.join(LAB, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
