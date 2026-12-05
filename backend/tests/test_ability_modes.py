"""四维训练扩展模式测试：多义 / 词性 / 近义 / 词形 / 真题完形（2026-12-05）。"""
from __future__ import annotations

import pytest

from app.core import ability as ab
from app.db import VocabDB


@pytest.fixture()
def db(tmp_path):
    d = VocabDB(str(tmp_path / "t.db"))
    d._conn.execute("INSERT INTO decks(key,name,level,total_words) VALUES('zhuanshengben','专升本','zsb',0)")
    d._conn.commit()
    deck = d._deck_id("zhuanshengben")
    ids = []
    for i, (w, m, ex) in enumerate([
            ("abandon", "v. 放弃；抛弃", "They had to abandon the car."),
            ("ability", "n. 能力；才能", "He has the ability to do it."),
            ("absorb", "v. 吸收；理解", "Plants absorb water."),
            ("abstract", "adj. 抽象的；n. 摘要", "an abstract idea"),
            ("academic", "adj. 学术的；n. 学者", "academic research"),
    ]):
        d._conn.execute(
            "INSERT INTO words(deck_id, word, meaning, example, phonetic) VALUES(?,?,?,?,?)",
            (deck, w, m, ex, "/x/"))
        wid = d._conn.execute("SELECT id FROM words WHERE word=?", (w,)).fetchone()[0]
        d._conn.execute(
            "INSERT INTO review_state(word_id, n, interval_days, ease, due_date, mastered)"
            " VALUES(?,1,1,2.5,'2026-12-01',0)", (wid,))
        ids.append(wid)
    d._conn.commit()
    return d


@pytest.mark.parametrize("mode,dim", [
    ("polysemy", "meaning"), ("pos", "meaning"),
    ("synonym", "meaning"), ("word_form", "recall"),
])
def test_extended_modes_build_and_score(db, mode, dim):
    r = ab.build_training(db, "zhuanshengben", dim, limit=5, mode=mode)
    assert r["count"] >= 1, f"{mode} 没生成题"
    item = r["items"][0]
    assert "_expected" not in item
    if item["mode"] == "choice":
        wrong = ab.submit_answer(db, "zhuanshengben", dim, item["word_id"], "Z",
                                 item["seed"], mode=mode)
        assert wrong["correct"] is False
        key = next(o["key"] for o in item["options"] if o["text"] == wrong["expected"])
        right = ab.submit_answer(db, "zhuanshengben", dim, item["word_id"], key,
                                 item["seed"], mode=mode)
        assert right["correct"] is True
    else:
        wrong = ab.submit_answer(db, "zhuanshengben", dim, item["word_id"], "xxx",
                                 item["seed"], mode=mode)
        assert wrong["correct"] is False
        right = ab.submit_answer(db, "zhuanshengben", dim, item["word_id"],
                                 wrong["expected"], item["seed"], mode=mode)
        assert right["correct"] is True


def test_cloze_mode_uses_real_exam_data(db):
    r = ab.build_training(db, "zhuanshengben", "context", limit=3, mode="cloze")
    assert r["count"] >= 1
    item = r["items"][0]
    assert item["qid"] and item["word_id"] is None
    assert "（第" in item["prompt"]
    res = ab.submit_answer(db, "zhuanshengben", "context", None, "",
                           item["seed"], mode="cloze", qid=item["qid"])
    assert res["expected"] in "ABCD"


def test_modes_do_not_touch_fsrs(db):
    wid = db._query("SELECT id FROM words WHERE word='ability'")[0][0]
    before = db._query("SELECT due_date, stability, difficulty FROM review_state WHERE word_id=?", (wid,))
    ab.build_training(db, "zhuanshengben", "meaning", limit=3, mode="polysemy")
    ab.submit_answer(db, "zhuanshengben", "meaning", wid, "A", 1, mode="pos")
    after = db._query("SELECT due_date, stability, difficulty FROM review_state WHERE word_id=?", (wid,))
    assert before == after


def test_weak_words_are_prioritized(db):
    """能力回灌：连续答错的词在专项训练里排最前（不是只展示）。"""
    wid = db._query("SELECT id FROM words WHERE word='absorb'")[0][0]
    db.record_ability(wid, "meaning", False, source="test")
    db.record_ability(wid, "meaning", False, source="test")
    weak = db.ability_weak("meaning", 10)
    assert weak and weak[0]["word_id"] == wid
    r = ab.build_training(db, "zhuanshengben", "meaning", limit=1, mode="")
    assert r["items"] and r["items"][0]["word_id"] == wid


def test_weak_words_enter_daily_queue_without_touching_fsrs(tmp_path):
    """V3.1 回灌：薄弱词以额外卡进入标准会话；作答不改变其 FSRS 排程。"""
    from app.core.study import SessionType, StudyService
    d = VocabDB(str(tmp_path / "w.db"))
    d._conn.execute("INSERT INTO decks(key,name,level,total_words) VALUES('zhuanshengben','专升本','zsb',0)")
    d._conn.execute("INSERT INTO decks(key,name,level,total_words) VALUES('cet4','四级','cet4',0)")
    d._conn.commit()
    deck = d._deck_id("zhuanshengben")
    cet4 = d._deck_id("cet4")
    import datetime
    today = datetime.date.today().isoformat()
    tmrw = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    _WORDS = ['abandon', 'ability', 'absorb', 'abstract', 'academic', 'accept', 'access', 'accident', 'accompany', 'accomplish', 'according', 'account', 'accurate', 'accuse', 'achieve', 'acquire', 'across', 'action', 'active', 'actual', 'adapt', 'address', 'adjust', 'admire', 'admit', 'adopt', 'advance', 'advantage', 'adventure', 'advertise', 'advice', 'affect', 'afford', 'agency', 'agenda', 'aggressive', 'agree', 'agriculture', 'alarm', 'alcohol', 'alert', 'alike', 'alive', 'allow', 'almost', 'alone', 'along', 'already', 'alter', 'alternative', 'although', 'altogether', 'amaze', 'ambition', 'amount', 'analyse', 'ancient', 'anger', 'angle', 'announce', 'annual', 'anxiety', 'anxious', 'apart', 'apologize', 'appeal', 'appear', 'appetite', 'applaud', 'apply', 'appoint', 'approach']
    weak_wid = None
    for i in range(72):
        w = _WORDS[i]
        d._conn.execute("INSERT INTO words(deck_id,word,meaning,exam_freq,in_zsb_syllabus) VALUES(?,?,?,?,?)",
                        (deck, w, "测试", 5, 1))
        wid = d._conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        d._conn.execute("INSERT INTO words(deck_id,word,meaning,exam_freq) VALUES(?,?,?,?)",
                        (cet4, w, "测试", 5))
        d._conn.execute("INSERT INTO review_state(word_id,n,interval_days,ease,due_date,mastered)"
                        " VALUES(?,1,1,2.5,?,0)", (wid, today if i < 70 else tmrw))
        if i == 70:
            weak_wid = wid
    d._conn.commit()
    d.record_ability(weak_wid, "recall", False, source="t")
    d.record_ability(weak_wid, "recall", False, source="t")
    d.record_ability(weak_wid, "meaning", False, source="t")
    d.record_ability(weak_wid, "meaning", False, source="t")

    svc = StudyService(d)
    sess = svc.start_session("zhuanshengben", SessionType.NORMAL)
    weak_cards = [c for c in sess["cards"] if c.get("is_weak")]
    assert weak_cards, "薄弱词没有进入每日队列"
    assert weak_cards[0]["word_id"] == weak_wid
    assert "WEAK_BOOST" in weak_cards[0].get("selection_reason", [])
    before = d._query("SELECT due_date FROM review_state WHERE word_id=?", (weak_wid,))
    svc.answer(sess["session_id"], weak_wid, quality=5)
    after = d._query("SELECT due_date FROM review_state WHERE word_id=?", (weak_wid,))
    assert before == after, "薄弱专项不得改写 FSRS 到期日"
