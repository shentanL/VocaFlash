# -*- coding: utf-8 -*-
"""PHASE 4B′ 新功能验证（只在副本上跑）。"""
import hashlib
import json
import os
import sqlite3
import sys

COPY = r"D:\VocaFlash-完整可运行版-20260906\VocaFlash\migrations\_work\vocabflash.copy.db"
PROD = r"D:\VocaFlash-完整可运行版-20260906\VocaFlash\backend\vocabflash.db"
out = {}

con = sqlite3.connect(COPY)
con.execute("PRAGMA foreign_keys = ON")
cur = con.cursor()

# ---- A. 原 words.id 全量一致 ----
prod = sqlite3.connect(f"file:{PROD}?mode=ro", uri=True)
ids_prod = {r[0] for r in prod.execute("SELECT id FROM words")}
ids_copy = {r[0] for r in cur.execute("SELECT id FROM words")}
out["A_ids_unchanged"] = (ids_prod == ids_copy, len(ids_prod), len(ids_copy))
prod.close()

# ---- B. 枚举映射 ----
out["B_enum"] = dict(cur.execute("SELECT legacy_value, protocol_value FROM legacy_enum_map"))

# ---- C. 资产幂等（UNIQUE sha256 + ingest_log）----
sense = cur.execute("SELECT sense_id, word_id FROM senses LIMIT 1").fetchone()
sha = hashlib.sha256(b"phase4b-test-image").hexdigest()
asset = ("ASSET-W%d-01-CARD" % sense[1], sense[1], sense[0], "programmatic_card",
         "migrations/_work/fake_card.png", sha, 1234, 900, 620, 1, "PASS", "verified",
         "visual-auditor", "2026-11-04T19:00:00+08:00", "test", "programmatic_card", "2026-11-04T19:00:00+08:00")
cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
               version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", asset)
cur.execute("INSERT INTO assets_card (asset_id,spec_version,card_spec_json) VALUES (?,?,?)",
            (asset[0], "CARD-SPEC-1.1", json.dumps({"spec_version": "CARD-SPEC-1.1"})))
cur.execute("INSERT INTO asset_ingest_log (task_id,sense_id,sha256,asset_id,ingested_at) VALUES (?,?,?,?,?)",
            ("TASK-T1", sense[0], sha, asset[0], "2026-11-04T19:00:00+08:00"))
try:
    cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
                   version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                ("ASSET-DUP", sense[1], sense[0], "programmatic_card", "x.png", sha, 1, 1, 1, 2,
                 "PASS", "verified", "", "", "", "programmatic_card", "2026-11-04T19:00:01+08:00"))
    out["C_dup_asset_blocked"] = False
    con.rollback()
except sqlite3.IntegrityError as e:
    out["C_dup_asset_blocked"] = True
    out["C_dup_reason"] = str(e)

try:
    cur.execute("INSERT INTO asset_ingest_log (task_id,sense_id,sha256,asset_id,ingested_at) VALUES (?,?,?,?,?)",
                ("TASK-T1", sense[0], sha, asset[0], "2026-11-04T19:00:02+08:00"))
    out["C_dup_ingest_blocked"] = False
    con.rollback()
except sqlite3.IntegrityError as e:
    out["C_dup_ingest_blocked"] = True
    out["C_dup_ingest_reason"] = str(e)

# ---- D. 三类元数据隔离 ----
cur.execute("SELECT COUNT(*) FROM assets_real_photo WHERE asset_id=?", (asset[0],))
out["D_card_has_no_real_row"] = (cur.execute("SELECT COUNT(*) FROM assets_real_photo WHERE asset_id=?", (asset[0],)).fetchone()[0] == 0)
try:
    cur.execute("""INSERT INTO assets_real_photo (asset_id,source_url) VALUES (?,?)""", (asset[0], "https://x"))
    out["D_cross_type_blocked"] = False
    con.rollback()
except sqlite3.IntegrityError:
    out["D_cross_type_blocked"] = True  # 主键冲突：同一 asset_id 不能同时有两类元数据

# ---- E. 回滚测试 ----
before = cur.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
cur.execute("BEGIN")
cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
               version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
               VALUES ('ASSET-RB',1,(SELECT sense_id FROM senses LIMIT 1),'programmatic_card','r.png',
               'deadbeef',1,1,1,9,'PASS','verified','','','','programmatic_card','2026-11-04T19:01:00+08:00')""")
con.rollback()
after = cur.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
out["E_rollback_ok"] = (before == after, before, after)

# ---- F. 重启后完整性 ----
con.commit(); con.close()
con2 = sqlite3.connect(COPY); con2.execute("PRAGMA foreign_keys=ON")
out["F_quick_check"] = con2.execute("PRAGMA quick_check").fetchone()[0]
out["F_asset_count"] = con2.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
out["F_sense_count"] = con2.execute("SELECT COUNT(*) FROM senses").fetchone()[0]
out["F_fk_violations"] = len(con2.execute("PRAGMA foreign_key_check").fetchall())
con2.close()

print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
