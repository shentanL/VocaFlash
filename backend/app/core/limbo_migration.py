#!/usr/bin/env python3
"""D7 limbo review_state 迁移工具（纯 sqlite3，手动一次性执行）。

Limbo row = 空壳复习记录（reps/n/interval/stability 等全 0、无 last_review）
且没有任何其它带 word_id 的表引用它。迁移流程：归档 → 生词本归属
（同 headword 已有真实状态则回写 review_state.collected=1，否则建
source='legacy_collect' 的 pending pin）→ 删除 → 不变量校验；支持 rollback。

CLI:
    python -m app.core.limbo_migration report DB
    python -m app.core.limbo_migration dry-run DB
    python -m app.core.limbo_migration apply DB --batch B1 --i-have-a-backup
    python -m app.core.limbo_migration rollback DB --batch B1
    python -m app.core.limbo_migration backup SRC DST
"""
import argparse
import json
import sqlite3
import sys
import time

ARCHIVE = "review_state_limbo_archive"
ACTIONS = "limbo_batch_actions"

_ZERO_COLS = ("reps", "n", "interval_days", "lapses", "mastery_lapses", "mastered",
              "consecutive_correct", "consecutive_wrong", "fsrs_step", "stability", "difficulty")

# same preference order as VocabDB._resolve_pin_word in 940eb82
_DECK_ORDER = "CASE d.key WHEN 'zhuanshengben' THEN 0 WHEN 'cet4' THEN 1 WHEN 'zhongkao' THEN 2 ELSE 3 END"


def _cols(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]


def evidence_tables(conn):
    """Every table (except review_state, the archive and learning_pins) that carries a word_id column."""
    out = []
    for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        if t in ("review_state", ARCHIVE, ACTIONS, "learning_pins"):
            continue
        if "word_id" in _cols(conn, t):
            out.append(t)
    return sorted(out)


def empty_predicate(conn, a="r"):
    cols = set(_cols(conn, "review_state"))
    p = [f"COALESCE({a}.{c},0)=0" for c in _ZERO_COLS if c in cols]
    if "last_review" in cols:
        p.append(f"COALESCE({a}.last_review,'')=''")
    if "mastery_state" in cols:
        p.append(f"COALESCE({a}.mastery_state,'learning') IN ('learning','')")
    if "fsrs_state" in cols:
        p.append(f"COALESCE({a}.fsrs_state,1)=1")
    return " AND ".join(p)


def real_state_predicate(a="s"):
    return f"(COALESCE({a}.reps,0)>0 OR COALESCE({a}.n,0)>0 OR COALESCE({a}.interval_days,0)>0)"


def _no_evidence(conn, a="r"):
    return " AND ".join(f"NOT EXISTS (SELECT 1 FROM {t} x WHERE x.word_id={a}.word_id)"
                        for t in evidence_tables(conn)) or "1=1"


def report(conn):
    """Read-only.  The numbers the project's agent must print before anything is applied."""
    ep = empty_predicate(conn)
    coll = "COALESCE(r.collected,0)" if "collected" in _cols(conn, "review_state") else "0"
    rep = {"review_state_rows": conn.execute("SELECT COUNT(*) FROM review_state").fetchone()[0],
           "empty_rows_total": conn.execute(f"SELECT COUNT(*) FROM review_state r WHERE {ep}").fetchone()[0],
           "empty_orphans_no_words_row": conn.execute(
               f"SELECT COUNT(*) FROM review_state r WHERE {ep} AND NOT EXISTS (SELECT 1 FROM words w WHERE w.id=r.word_id)"
           ).fetchone()[0]}
    blocked = {t: conn.execute(
        f"SELECT COUNT(*) FROM review_state r WHERE {ep} AND EXISTS (SELECT 1 FROM {t} x WHERE x.word_id=r.word_id)"
    ).fetchone()[0] for t in evidence_tables(conn)}
    rep["empty_rows_blocked_by_evidence"] = {k: v for k, v in blocked.items() if v}
    rows = conn.execute(
        f"SELECT r.word_id, LOWER(w.word), w.deck_id, {coll}, "
        f"EXISTS(SELECT 1 FROM words w2 JOIN review_state s ON s.word_id=w2.id WHERE LOWER(w2.word)=LOWER(w.word) "
        f"AND w2.id<>r.word_id AND {real_state_predicate('s')}) "
        f"FROM review_state r JOIN words w ON w.id=r.word_id WHERE {ep} AND {_no_evidence(conn)} ORDER BY r.word_id").fetchall()
    rep["candidates"] = len(rows)
    rep["collected"] = sum(1 for x in rows if x[3])
    rep["not_collected"] = sum(1 for x in rows if not x[3])
    rep["collected_with_real_state_on_a_sibling_row"] = sum(1 for x in rows if x[3] and x[4])
    by_deck = {}
    for x in rows:
        d = by_deck.setdefault(x[2], {"collected": 0, "not_collected": 0})
        d["collected" if x[3] else "not_collected"] += 1
    rep["by_deck"] = by_deck
    rep["evidence_tables_checked"] = evidence_tables(conn)
    rep["candidate_word_ids"] = [x[0] for x in rows]
    return rep


def _ensure_tables(conn):
    if not _cols(conn, "learning_pins"):
        raise RuntimeError("learning_pins does not exist: deploy the code from 940eb82 (or later) first")
    defs = ", ".join(f"{c[1]} {c[2] or ''}".strip() for c in conn.execute("PRAGMA table_info(review_state)"))
    conn.execute(f"CREATE TABLE IF NOT EXISTS {ARCHIVE} ("
                 "archive_id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT NOT NULL, archived_at TEXT NOT NULL, "
                 "headword_lc TEXT NOT NULL, deck_id INTEGER, restored_at TEXT, " + defs + ")")
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{ARCHIVE}_batch ON {ARCHIVE}(batch_id, word_id)")
    conn.execute(f"CREATE TABLE IF NOT EXISTS {ACTIONS} ("
                 "id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id TEXT NOT NULL, kind TEXT NOT NULL, "
                 "word_key TEXT, word_id INTEGER, prev_json TEXT DEFAULT '')")


def apply_batch(conn, batch_id, now=None, dry_run=False):
    now = now or time.strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute("BEGIN IMMEDIATE")
    try:
        _ensure_tables(conn)
        ep = empty_predicate(conn)
        coll = "COALESCE(r.collected,0)" if "collected" in _cols(conn, "review_state") else "0"
        conn.execute("DROP TABLE IF EXISTS temp._limbo_ids")
        conn.execute(
            f"CREATE TEMP TABLE _limbo_ids AS SELECT r.word_id AS word_id, LOWER(w.word) AS hw, w.deck_id AS deck_id, "
            f"{coll} AS collected FROM review_state r JOIN words w ON w.id=r.word_id WHERE {ep} AND {_no_evidence(conn)}")
        n_cand = conn.execute("SELECT COUNT(*) FROM temp._limbo_ids").fetchone()[0]
        before_rows = conn.execute("SELECT COUNT(*) FROM review_state").fetchone()[0]
        if dry_run or n_cand == 0:
            conn.execute("ROLLBACK")
            return {"batch_id": batch_id, "dry_run": dry_run, "candidates": n_cand, "migrated": 0,
                    "review_state_before": before_rows, "review_state_after": before_rows}
        rcols = _cols(conn, "review_state")
        conn.execute(
            f"INSERT INTO {ARCHIVE}(batch_id, archived_at, headword_lc, deck_id, {', '.join(rcols)}) "
            f"SELECT ?, ?, l.hw, l.deck_id, {', '.join('r.' + c for c in rcols)} "
            f"FROM review_state r JOIN temp._limbo_ids l ON l.word_id=r.word_id", (batch_id, now))
        n_sib = n_pin_new = n_pin_re = 0
        for wid, hw, deck_id, collected in conn.execute(
                "SELECT word_id, hw, deck_id, collected FROM temp._limbo_ids WHERE collected=1 ORDER BY word_id").fetchall():
            sib = conn.execute(
                f"SELECT s.word_id, COALESCE(s.collected,0) FROM review_state s JOIN words w2 ON w2.id=s.word_id "
                f"WHERE LOWER(w2.word)=? AND s.word_id<>? AND {real_state_predicate('s')} "
                f"AND s.word_id NOT IN (SELECT word_id FROM temp._limbo_ids) ORDER BY w2.deck_id LIMIT 1", (hw, wid)).fetchone()
            if sib:
                conn.execute("UPDATE review_state SET collected=1 WHERE word_id=?", (sib[0],))
                conn.execute(f"INSERT INTO {ACTIONS}(batch_id, kind, word_key, word_id, prev_json) VALUES(?,?,?,?,?)",
                             (batch_id, "sibling_collected", hw, sib[0], json.dumps({"collected": sib[1]})))
                n_sib += 1
                continue
            target = conn.execute(
                f"SELECT w.id FROM words w JOIN decks d ON d.id=w.deck_id WHERE LOWER(w.word)=? "
                f"ORDER BY {_DECK_ORDER}, w.id LIMIT 1", (hw,)).fetchone()
            tid = target[0] if target else wid
            pin = conn.execute("SELECT id, state, source, collected, word_id, released_at FROM learning_pins WHERE word_key=?", (hw,)).fetchone()
            if pin is None:
                conn.execute(
                    "INSERT INTO learning_pins(word_key, word_id, source, collected, state, created_at, updated_at, released_at)"
                    " VALUES(?,?,?,?,?,?,?,?)", (hw, tid, "legacy_collect", 1, "pending", now, now, ""))
                conn.execute(f"INSERT INTO {ACTIONS}(batch_id, kind, word_key, word_id) VALUES(?,?,?,?)",
                             (batch_id, "pin_created", hw, tid))
                n_pin_new += 1
            else:
                pid, state, src, pcol, pwid, prel = pin
                if state == "released":      # the earlier bookmark is the reason it is in the notebook: bring it back
                    prev = {"case": "reactivated", "state": state, "source": src, "collected": pcol, "word_id": pwid, "released_at": prel}
                    conn.execute("UPDATE learning_pins SET state='pending', source='legacy_collect', collected=1, "
                                 "word_id=?, updated_at=?, released_at='' WHERE id=?", (tid, now, pid))
                else:                        # live pin: only set the notebook flag
                    prev = {"case": "flag_only", "collected": pcol}
                    conn.execute("UPDATE learning_pins SET collected=1, updated_at=? WHERE id=?", (now, pid))
                conn.execute(f"INSERT INTO {ACTIONS}(batch_id, kind, word_key, word_id, prev_json) VALUES(?,?,?,?,?)",
                             (batch_id, "pin_reactivated", hw, pid, json.dumps(prev)))
                n_pin_re += 1
        conn.execute("DELETE FROM review_state WHERE word_id IN (SELECT word_id FROM temp._limbo_ids)")
        after_rows = conn.execute("SELECT COUNT(*) FROM review_state").fetchone()[0]
        n_arch = conn.execute(f"SELECT COUNT(*) FROM {ARCHIVE} WHERE batch_id=?", (batch_id,)).fetchone()[0]
        # ---- invariants: any failure rolls the whole batch back ----
        if n_arch != n_cand:
            raise RuntimeError(f"archive count {n_arch} != candidates {n_cand}")
        if before_rows - after_rows != n_cand:
            raise RuntimeError(f"deleted {before_rows - after_rows} != candidates {n_cand}")
        left = conn.execute(f"SELECT COUNT(*) FROM review_state r WHERE {ep} AND {_no_evidence(conn)}").fetchone()[0]
        if left:
            raise RuntimeError(f"{left} candidates still present after delete")
        lost = conn.execute(
            "SELECT COUNT(*) FROM temp._limbo_ids l WHERE l.collected=1 AND NOT EXISTS ("
            "SELECT 1 FROM learning_pins p WHERE p.word_key=l.hw AND p.collected=1 AND p.state IN ('pending','active')) "
            "AND NOT EXISTS (SELECT 1 FROM review_state s JOIN words w2 ON w2.id=s.word_id "
            "WHERE LOWER(w2.word)=l.hw AND COALESCE(s.collected,0)=1)").fetchone()[0]
        if lost:
            raise RuntimeError(f"{lost} notebook words would disappear")
        conn.execute("DROP TABLE IF EXISTS temp._limbo_ids")
        conn.execute("COMMIT")
        return {"batch_id": batch_id, "dry_run": False, "candidates": n_cand, "migrated": n_cand,
                "notebook_via_sibling_row": n_sib, "pins_created": n_pin_new, "pins_reactivated": n_pin_re,
                "review_state_before": before_rows, "review_state_after": after_rows}
    except Exception:
        conn.execute("ROLLBACK")
        raise


def rollback_batch(conn, batch_id, now=None):
    now = now or time.strftime("%Y-%m-%dT%H:%M:%S")
    conn.execute("BEGIN IMMEDIATE")
    try:
        kept = []
        for kind, hw, wid, prev in conn.execute(
                f"SELECT kind, word_key, word_id, prev_json FROM {ACTIONS} WHERE batch_id=? ORDER BY id DESC", (batch_id,)).fetchall():
            if kind == "pin_created":
                cur = conn.execute("DELETE FROM learning_pins WHERE word_key=? AND source='legacy_collect' AND state='pending'", (hw,))
                if cur.rowcount == 0:
                    kept.append(hw)          # the user has used it since: keep, report
            elif kind == "pin_reactivated":
                p = json.loads(prev or "{}")
                if p.get("case") == "reactivated":      # undo only while it is still exactly in the migrated state
                    conn.execute("UPDATE learning_pins SET state=?, source=?, collected=?, word_id=?, released_at=?, updated_at=? "
                                 "WHERE id=? AND source='legacy_collect' AND state='pending'",
                                 (p["state"], p["source"], p["collected"], p["word_id"], p["released_at"] or "", now, wid))
                else:
                    conn.execute("UPDATE learning_pins SET collected=? WHERE id=? AND collected=1", (p.get("collected", 0), wid))
            elif kind == "sibling_collected":
                conn.execute("UPDATE review_state SET collected=? WHERE word_id=?", (json.loads(prev).get("collected", 0), wid))
        arch_cols = set(_cols(conn, ARCHIVE))
        rs_cols = [c for c in _cols(conn, "review_state") if c in arch_cols]
        pending = conn.execute(f"SELECT COUNT(*) FROM {ARCHIVE} WHERE batch_id=? AND restored_at IS NULL", (batch_id,)).fetchone()[0]
        conn.execute(
            f"INSERT INTO review_state({', '.join(rs_cols)}) SELECT {', '.join('a.' + c for c in rs_cols)} FROM {ARCHIVE} a "
            f"WHERE a.batch_id=? AND a.restored_at IS NULL AND NOT EXISTS (SELECT 1 FROM review_state r WHERE r.word_id=a.word_id)", (batch_id,))
        skipped = [r[0] for r in conn.execute(
            f"SELECT a.word_id FROM {ARCHIVE} a WHERE a.batch_id=? AND a.restored_at IS NULL AND EXISTS "
            f"(SELECT 1 FROM review_state r WHERE r.word_id=a.word_id AND {real_state_predicate('r')})", (batch_id,))]
        if "collected" in _cols(conn, "review_state"):   # word learned since: old-style notebook flag on its real state
            conn.execute(f"UPDATE review_state SET collected=1 WHERE word_id IN (SELECT word_id FROM {ARCHIVE} "
                         f"WHERE batch_id=? AND restored_at IS NULL AND COALESCE(collected,0)=1)", (batch_id,))
        conn.execute(f"UPDATE {ARCHIVE} SET restored_at=? WHERE batch_id=? AND restored_at IS NULL", (now, batch_id))
        conn.execute(f"DELETE FROM {ACTIONS} WHERE batch_id=?", (batch_id,))
        conn.execute("COMMIT")
        return {"batch_id": batch_id, "archived_pending": pending, "kept_real_state_word_ids": skipped, "pins_kept_in_use": kept}
    except Exception:
        conn.execute("ROLLBACK")
        raise


def backup(src_path, dst_path):
    """SQLite online-backup API copy + integrity check of the copy."""
    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    dst = sqlite3.connect(dst_path)
    with dst:
        src.backup(dst)
    ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
    n = dst.execute("SELECT COUNT(*) FROM review_state").fetchone()[0]
    src.close(); dst.close()
    return {"integrity_check": ok, "review_state_rows": n}


def _open(path):
    c = sqlite3.connect(path, timeout=3, isolation_level=None)
    c.execute("PRAGMA busy_timeout=3000")
    return c


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["report", "dry-run", "apply", "rollback", "backup"])
    ap.add_argument("db"); ap.add_argument("dst", nargs="?")
    ap.add_argument("--batch"); ap.add_argument("--i-have-a-backup", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "backup":
        print(backup(a.db, a.dst)); return 0
    conn = _open(a.db)
    if a.cmd == "report":
        r = report(conn); r.pop("candidate_word_ids"); print(r)
    elif a.cmd == "dry-run":
        print(apply_batch(conn, a.batch or "dry", dry_run=True))
    elif a.cmd == "apply":
        if not (a.batch and a.i_have_a_backup):
            print("refusing: need --batch ID and --i-have-a-backup"); return 2
        print(apply_batch(conn, a.batch))
    elif a.cmd == "rollback":
        if not a.batch:
            print("refusing: need --batch ID"); return 2
        print(rollback_batch(conn, a.batch))
    return 0


if __name__ == "__main__":
    sys.exit(main())
