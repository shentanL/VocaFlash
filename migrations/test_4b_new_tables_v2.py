# -*- coding: utf-8 -*-
"""PHASE 4B′ 新表验证 v2（SAVEPOINT 隔离；含类型守卫）"""
import hashlib, json, sqlite3

COPY = r"D:\VocaFlash-完整可运行版-20260906\VocaFlash\migrations\_work\vocabflash.copy.db"
PROD = r"D:\VocaFlash-完整可运行版-20260906\VocaFlash\backend\vocabflash.db"
out = {}
con = sqlite3.connect(COPY); con.execute("PRAGMA foreign_keys=ON"); cur = con.cursor()

prod = sqlite3.connect(f"file:{PROD}?mode=ro", uri=True)
ids_p = {r[0] for r in prod.execute("SELECT id FROM words")}
ids_c = {r[0] for r in cur.execute("SELECT id FROM words")}
out["A_ids_unchanged"] = [ids_p == ids_c, len(ids_p)]
prod.close()
out["B_enum"] = dict(cur.execute("SELECT legacy_value, protocol_value FROM legacy_enum_map"))

sense_id, word_id = cur.execute("SELECT sense_id, word_id FROM senses LIMIT 1").fetchone()
sha = hashlib.sha256(b"phase4b-test-image-2").hexdigest()
aid = "ASSET-W%d-01-CARD" % word_id

cur.execute("SAVEPOINT sp")
cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
               version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (aid, word_id, sense_id, "programmatic_card", "migrations/_work/fake.png", sha, 1234,
             900, 620, 1, "PASS", "verified", "visual-auditor", "2026-11-04T19:00:00+08:00", "test",
             "programmatic_card", "2026-11-04T19:00:00+08:00"))
cur.execute("INSERT INTO assets_card (asset_id,spec_version,card_spec_json) VALUES (?,?,?)",
            (aid, "CARD-SPEC-1.1", "{}"))
cur.execute("INSERT INTO asset_ingest_log (task_id,sense_id,sha256,asset_id,ingested_at) VALUES (?,?,?,?,?)",
            ("TASK-T1", sense_id, sha, aid, "2026-11-04T19:00:00+08:00"))
cur.execute("RELEASE sp")
out["C1_card_asset_created"] = cur.execute("SELECT COUNT(*) FROM assets WHERE asset_id=?", (aid,)).fetchone()[0] == 1
out["C2_card_meta_ok"] = cur.execute("SELECT COUNT(*) FROM assets_card WHERE asset_id=?", (aid,)).fetchone()[0] == 1
out["C3_card_has_no_real_row"] = cur.execute("SELECT COUNT(*) FROM assets_real_photo WHERE asset_id=?", (aid,)).fetchone()[0] == 0

cur.execute("SAVEPOINT sp2")
try:
    cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
                   version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
                   VALUES ('ASSET-DUP',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (word_id, sense_id, "programmatic_card", "x.png", sha, 1, 1, 1, 2, "PASS", "verified",
                 "", "", "", "programmatic_card", "2026-11-04T19:00:01+08:00"))
    out["C4_dup_blocked"] = False
except sqlite3.IntegrityError as e:
    out["C4_dup_blocked"] = True; out["C4_reason"] = str(e)
cur.execute("ROLLBACK TO sp2"); cur.execute("RELEASE sp2")

cur.execute("SAVEPOINT sp3")
try:
    cur.execute("INSERT INTO asset_ingest_log (task_id,sense_id,sha256,asset_id,ingested_at) VALUES (?,?,?,?,?)",
                ("TASK-T1", sense_id, sha, aid, "2026-11-04T19:00:02+08:00"))
    out["C5_dup_ingest_blocked"] = False
except sqlite3.IntegrityError as e:
    out["C5_dup_ingest_blocked"] = True; out["C5_reason"] = str(e)
cur.execute("ROLLBACK TO sp3"); cur.execute("RELEASE sp3")

cur.execute("SAVEPOINT sp4")
try:
    cur.execute("INSERT INTO assets_real_photo (asset_id,source_url) VALUES (?,?)", (aid, "https://x"))
    out["D_cross_type_blocked"] = False
except sqlite3.Error as e:
    out["D_cross_type_blocked"] = True; out["D_reason"] = str(e)[:70]
cur.execute("ROLLBACK TO sp4"); cur.execute("RELEASE sp4")

before = cur.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
cur.execute("BEGIN")
cur.execute("""INSERT INTO assets (asset_id,word_id,sense_id,asset_type,file_path,sha256,bytes,width,height,
               version,verdict,verification_status,verdict_by,verdict_at,verdict_reason,source_type,created_at)
               VALUES ('ASSET-RB',?,?,'programmatic_card','r.png','deadbeef',1,1,1,9,'PASS','verified',
               '','','','programmatic_card','2026-11-04T19:01:00+08:00')""", (word_id, sense_id))
con.rollback()
after = cur.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
out["E_rollback_ok"] = [before == after, before, after]

con.commit(); con.close()
c2 = sqlite3.connect(COPY); c2.execute("PRAGMA foreign_keys=ON")
out["F_quick_check"] = c2.execute("PRAGMA quick_check").fetchone()[0]
out["F_assets"] = c2.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
out["F_senses"] = c2.execute("SELECT COUNT(*) FROM senses").fetchone()[0]
out["F_fk_violations"] = len(c2.execute("PRAGMA foreign_key_check").fetchall())
out["F_triggers"] = [r[0] for r in c2.execute("SELECT name FROM sqlite_master WHERE type='trigger'")]
c2.close()
print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
