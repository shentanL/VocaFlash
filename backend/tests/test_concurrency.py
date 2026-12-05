"""并发与幂等：真实多线程写入不丢、不重复。"""
from __future__ import annotations

import threading

import pytest

from app.core.study import SessionType, StudyService
from app.db import VocabDB


@pytest.fixture()
def db(tmp_path):
    d = VocabDB(str(tmp_path / "c.db"))
    d._conn.execute("INSERT INTO decks(key,name,level,total_words) VALUES('zhuanshengben','专升本','zsb',0)")
    d._conn.commit()
    return d


def test_concurrent_ability_writes(db):
    d = db
    deck = d._deck_id("zhuanshengben")
    ids = []
    for i in range(20):
        d._conn.execute("INSERT INTO words(deck_id, word, meaning, exam_freq) VALUES(?,?,?,?)",
                        (deck, f"word{i:02d}x", "测试", 5))
        ids.append(d._conn.execute("SELECT last_insert_rowid()").fetchone()[0])
    d._conn.commit()

    errors = []

    def work(wid):
        try:
            for _ in range(10):
                d.record_ability(wid, "meaning", True, source="concurrency_test")
        except Exception as e:  # noqa: BLE001
            errors.append(repr(e))

    threads = [threading.Thread(target=work, args=(wid,)) for wid in ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors, errors[:3]
    n = d._query("SELECT COUNT(*) FROM ability_events WHERE source='concurrency_test'")[0][0]
    assert n == 200


def test_duplicate_answer_is_rejected(db):
    d = db
    deck = d._deck_id("zhuanshengben")
    d._conn.execute("INSERT INTO decks(key,name,level,total_words) VALUES('cet4','四级','cet4',0)")
    cet4 = d._conn.execute("SELECT id FROM decks WHERE key='cet4'").fetchone()[0]
    d._conn.execute("INSERT INTO words(deck_id, word, meaning, example, exam_freq, in_zsb_syllabus)"
                    " VALUES(?,?,?,?,?,?)", (deck, "abandon", "v. 放弃", "They abandon it.", 9, 1))
    wid = d._conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    d._conn.execute("INSERT INTO words(deck_id, word, meaning, exam_freq) VALUES(?,?,?,?)",
                    (cet4, "abandon", "v. 放弃", 9))
    d._conn.execute("INSERT INTO review_state(word_id, n, interval_days, ease, due_date, mastered)"
                    " VALUES(?,1,1,2.5,date('now'),0)", (wid,))
    d._conn.commit()
    svc = StudyService(d)
    sess = svc.start_session("zhuanshengben", SessionType.NORMAL)
    card = sess["cards"][0]
    svc.answer(sess["session_id"], card["word_id"], quality=3)
    with pytest.raises(ValueError):
        svc.answer(sess["session_id"], card["word_id"], quality=3)
    n = d._query("SELECT COUNT(*) FROM session_answers WHERE session_id=?", (sess["session_id"],))[0][0]
    assert n == 1
