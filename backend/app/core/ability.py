# -*- coding: utf-8 -*-
"""V3 四维能力模型 · 训练与判分（2026-12-05）。

维度：meaning 词义识别 / recall 主动提取 / spelling 拼写 / context 语境理解。
数据：训练从真实词库与真实真题（exam_bank.json）生成，不虚构题目。
判分：meaning/context 用确定性选项（seed 决定顺序，服务端可复算）；
      recall/spelling 用规范化全等（大小写/撇号归一）。
"""
from __future__ import annotations

import hashlib
import json
import os
import random
from functools import lru_cache

from .eligibility import normalize

DIMS = {"meaning": "词义识别", "recall": "主动提取",
        "spelling": "拼写", "context": "语境理解"}

_EXAM_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "data", "exam_bank.json")

_DATA_DIR = os.path.dirname(_EXAM_FILE)


@lru_cache(maxsize=1)
def _synonym_groups() -> list[dict]:
    try:
        raw = json.load(open(os.path.join(_DATA_DIR, "synonym_groups.json"), encoding="utf-8"))
    except Exception:
        return []
    groups = raw.get("groups", []) if isinstance(raw, dict) else raw
    return [g for g in groups if g.get("sense") and len(g.get("words") or []) == 2]


@lru_cache(maxsize=1)
def _word_forms() -> dict[str, dict]:
    try:
        raw = json.load(open(os.path.join(_DATA_DIR, "word_forms.json"), encoding="utf-8"))
    except Exception:
        return {}
    return {x["base"].lower(): x for x in raw.get("forms", []) if x.get("base")}


_POS_LABEL = {"n": "n. 名词", "v": "v. 动词", "adj": "adj. 形容词", "adv": "adv. 副词",
              "prep": "prep. 介词", "conj": "conj. 连词", "pron": "pron. 代词",
              "num": "num. 数词", "art": "art. 冠词", "int": "int. 感叹词"}


def _pos_tag(meaning: str) -> str:
    import re
    m = re.search(r"\b(n|v|adj|adv|prep|conj|pron|num|art|int)\.", meaning or "")
    return m.group(1) if m else ""


def _senses(meaning: str) -> list[str]:
    import re
    parts = [x.strip() for x in re.split(r"[；;]", meaning or "") if x.strip()]
    return [x for x in parts if x]


@lru_cache(maxsize=1)
def _cloze_items() -> list[dict]:
    """真题里可判分的四选一完形题（真实材料，非生成）。"""
    try:
        bank = json.load(open(_EXAM_FILE, encoding="utf-8"))
    except Exception:
        return []
    out = []
    for book in bank:
        for sec in book.get("sections", []):
            if sec.get("type") != "cloze":
                continue
            for q in sec.get("questions") or []:
                opts = q.get("options") or {}
                if q.get("answer") in opts and len(opts) >= 4:
                    passage = (sec.get("passage") or "").strip()
                    ctx = ""
                    if passage:
                        import re as _re
                        parts = _re.split(r"(?<=[.!?])\s+", passage)
                        hit = next((x for x in parts if _re.search(r"\b%s\b" % q.get("no"), x)), "")
                        ctx = (hit or parts[0])[:400]
                    out.append({"source": book.get("title", book.get("source", "")),
                                "no": q.get("no"), "prompt": q.get("question", ""),
                                "context": ctx, "options": opts, "answer": q.get("answer")})
    return out


def _seed_value(word_id: int, dim: str, day: str) -> int:
    h = hashlib.sha1(f"{word_id}:{dim}:{day}".encode("utf-8")).hexdigest()
    return int(h[:8], 16)


def _pick_words(db, deck_key: str, dim: str, limit: int) -> list[dict]:
    """选词：该维度薄弱词优先 → 到期词 → 已学词随机（不引入未学词）。"""
    did = db._deck_id(deck_key)
    if did is None:
        raise ValueError(f"未知词库: {deck_key}")
    weak_ids = [w["word_id"] for w in db.ability_weak(dim, limit * 2)]
    rows = []
    if weak_ids:
        marks = ",".join("?" * len(weak_ids))
        rows += db._query(
            f"SELECT id, word, phonetic, meaning, example FROM words"
            f" WHERE deck_id=? AND id IN ({marks})",
            (did, *weak_ids))
    if len(rows) < limit:
        need = limit - len(rows)
        have = {r[0] for r in rows}
        import datetime as _dt
        due = db.due_words(did, _dt.date.today().isoformat(), need + len(have))
        for d in due:
            if d["id"] not in have:
                rows.append((d["id"], d["word"], d.get("phonetic", ""),
                             d.get("meaning", ""), d.get("example", "")))
                have.add(d["id"])
                if len(rows) >= limit:
                    break
    if len(rows) < limit:
        # 兜底：已学词里随机补（训练只测学过的词，不引入生词）
        have = {r[0] for r in rows}
        extra = db._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example FROM words w"
            " JOIN review_state r ON r.word_id=w.id WHERE w.deck_id=?"
            " AND w.id NOT IN (%s) ORDER BY RANDOM() LIMIT ?" % (
                ",".join("?" * len(have)) if have else "0"), (did, *have, limit - len(rows)))
        rows += extra
    rows = rows[:limit]
    return [{"id": r[0], "word": r[1], "phonetic": r[2] or "",
             "meaning": r[3] or "", "example": r[4] or ""} for r in rows]


def _distractor_meanings(db, deck_key: str, exclude_word_id: int,
                         exclude_meaning: str, n: int = 3) -> list[str]:
    did = db._deck_id(deck_key)
    rows = db._query(
        "SELECT meaning FROM words WHERE deck_id=? AND id<>? AND meaning<>''"
        " AND meaning<>? GROUP BY meaning ORDER BY RANDOM() LIMIT ?",
        (did, exclude_word_id, exclude_meaning, n * 3))
    out = []
    for (m,) in rows:
        m = (m or "").strip()
        if m and m not in out and m != exclude_meaning:
            out.append(m)
        if len(out) >= n:
            break
    return out


def _distractor_words(db, deck_key: str, exclude_word_id: int, word: str, n: int = 3) -> list[str]:
    did = db._deck_id(deck_key)
    rows = db._query(
        "SELECT word FROM words WHERE deck_id=? AND id<>? AND LOWER(word)<>LOWER(?)"
        " AND length(word)>=3 ORDER BY ABS(length(word)-?)+RANDOM()%3 LIMIT ?",
        (did, exclude_word_id, word, len(word), n * 3))
    out = []
    for (w,) in rows:
        if w and w.lower() not in [x.lower() for x in out] and w.lower() != word.lower():
            out.append(w)
        if len(out) >= n:
            break
    return out


def _option_list(correct: str, distractors: list[str], seed: int) -> tuple[list[dict], str]:
    items = [correct] + distractors
    rnd = random.Random(seed)
    rnd.shuffle(items)
    keys = "ABCD"
    options = [{"key": keys[i], "text": t} for i, t in enumerate(items[:4])]
    correct_key = next(o["key"] for o in options if o["text"] == correct)
    return options, correct_key


def _syn_item(db, deck_key, w, seed):
    groups = [g for g in _synonym_groups()
              if w["word"].lower() in [x.lower() for x in g["words"]]]
    if not groups:
        return None
    g = groups[seed % len(groups)]
    partner = next(x for x in g["words"] if x.lower() != w["word"].lower())
    opts, _ = _option_list(partner, _distractor_words(db, deck_key, w["id"], partner), seed)
    return {"word_id": w["id"], "prompt": "「%s」对应哪个词？" % g["sense"],
            "sub": "近义辨析 · 选同义词", "mode": "choice",
            "options": opts, "seed": seed, "qmode": "synonym",
            "_expected": partner}

def _poly_item(db, deck_key, w, seed):
    senses = _senses(w["meaning"])
    if len(senses) < 2:
        return None
    correct = senses[seed % len(senses)]
    opts, _ = _option_list(correct, _distractor_meanings(
        db, deck_key, w["id"], w["meaning"]), seed)
    return {"word_id": w["id"], "prompt": w["word"],
            "sub": "一词多义 · 选出正确义项", "mode": "choice",
            "options": opts, "seed": seed, "qmode": "polysemy",
            "_expected": correct}

def _pos_item(db, deck_key, w, seed):
    tag = _pos_tag(w["meaning"])
    if not tag:
        return None
    labels = [_POS_LABEL[k] for k in _POS_LABEL if k != tag]
    import random as _r
    distractors = _r.Random(seed).sample(labels, 3)
    opts, _ = _option_list(_POS_LABEL[tag], distractors, seed)
    return {"word_id": w["id"], "prompt": w["word"],
            "sub": "词性判断 · 选正确词性", "mode": "choice",
            "options": opts, "seed": seed, "qmode": "pos",
            "_expected": _POS_LABEL[tag]}

def _form_item(db, deck_key, w, seed):
    info = _word_forms().get(w["word"].lower())
    if not info:
        return None
    base_form = next((f for f in info["forms"]
                      if f.get("form", "").lower() == w["word"].lower()), None)
    targets = [f for f in info["forms"]
               if f.get("form", "").lower() != w["word"].lower()
               and f.get("pos") and f.get("form")]
    if not targets:
        return None
    import random as _r
    t = _r.Random(seed).choice(targets)
    src = (base_form or {}).get("pos") or "原形"
    return {"word_id": w["id"],
            "prompt": "%s（%s）的 %s 形式是？" % (w["word"], info.get("zh", w["meaning"]), t["pos"]),
            "sub": "词形变化 · 由 %s 变 %s" % (src, t["pos"]), "mode": "type",
            "seed": seed, "qmode": "word_form", "_expected": t["form"]}


def _public(items: list[dict]) -> list[dict]:
    return [{k: v for k, v in it.items() if k != "_expected"} for it in items]


def build_training(db, deck_key: str, dim: str, limit: int = 10,
                   day: str = "", mode: str = "") -> dict:
    """生成一组四维训练题（不含答案；判分由 submit_answer 用同一 seed 复算）。

    mode 扩展（2026-12-05）：polysemy 多义辨析 / pos 词性 / synonym 近义 /
    word_form 词形变化 / cloze 真题完形。
    """
    import datetime
    day = day or datetime.date.today().isoformat()
    if dim not in DIMS:
        raise ValueError(f"未知维度: {dim}")
    if mode == "cloze":
        pool = _cloze_items()
        if not pool:
            raise ValueError("真题完形暂无可判分题目")
        import random as _r
        rnd = _r.Random(_seed_value(0, "cloze", day))
        picks = rnd.sample(pool, min(limit, len(pool)))
        items = []
        for i, q in enumerate(picks):
            opts = [{"key": k, "text": v} for k, v in q["options"].items()]
            prompt = (q.get("context") or "").strip()
            prompt = (prompt + "\n\n（第%s空）" % q["no"]) if prompt else q["prompt"]
            items.append({"word_id": None, "prompt": prompt,
                          "sub": "真题完形 · %s 第%s题" % (q["source"], q["no"]),
                          "mode": "choice", "options": opts,
                          "seed": _seed_value(i + 1, "cloze", day),
                          "qmode": "cloze",
                          "qid": "%s|%s" % (q["source"], q["no"])})
        return {"dim": dim, "label": DIMS[dim], "mode": mode,
                "items": _public(items), "count": len(items)}

    def _learned_row(text: str):
        rows = db._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example FROM words w"
            " JOIN review_state r ON r.word_id=w.id"
            " WHERE w.deck_id=? AND LOWER(w.word)=? LIMIT 1",
            (db._deck_id(deck_key), text.lower()))
        if not rows:
            return None
        r = rows[0]
        return {"id": r[0], "word": r[1], "phonetic": r[2] or "",
                "meaning": r[3] or "", "example": r[4] or ""}

    items = []
    if mode == "synonym":
        import random as _r
        groups = _synonym_groups()
        picks = list(groups)
        _r.Random(_seed_value(0, "synonym", day)).shuffle(picks)
        for g in picks:
            rows = [w for w in (_learned_row(x) for x in g["words"]) if w]
            if not rows:
                continue
            w = rows[0]
            item = _syn_item(db, deck_key, w, seed=_seed_value(w["id"], dim, day))
            if item:
                items.append(item)
            if len(items) >= limit:
                break
        return {"dim": dim, "label": DIMS[dim], "mode": mode,
                "items": _public(items), "count": len(items)}

    if mode == "word_form":
        import random as _r
        bases = [b for b in _word_forms() if _learned_row(b)]
        _r.Random(_seed_value(0, "word_form", day)).shuffle(bases)
        for base in bases:
            w = _learned_row(base)
            item = _form_item(db, deck_key, w, seed=_seed_value(w["id"], dim, day))
            if item:
                items.append(item)
            if len(items) >= limit:
                break
        return {"dim": dim, "label": DIMS[dim], "mode": mode,
                "items": _public(items), "count": len(items)}

    words = _pick_words(db, deck_key, dim, max(1, min(int(limit), 50)))
    for w in words:
        seed = _seed_value(w["id"], dim, day)
        if mode in ("polysemy", "pos"):
            item = {"polysemy": _poly_item, "pos": _pos_item}[mode](db, deck_key, w, seed)
            if item:
                items.append(item)
            continue
        if dim == "meaning":
            opts, _ = _option_list(w["meaning"], _distractor_meanings(
                db, deck_key, w["id"], w["meaning"]), seed)
            items.append({"word_id": w["id"], "prompt": w["word"], "sub": "选择正确释义",
                          "mode": "choice", "options": opts, "seed": seed})
        elif dim == "context":
            example = w["example"] or ""
            low = example.lower()
            if w["word"].lower() not in low:
                continue
            i = low.index(w["word"].lower())
            sentence = example[:i] + "____" + example[i + len(w["word"]):]
            opts, _ = _option_list(w["word"], _distractor_words(
                db, deck_key, w["id"], w["word"]), seed)
            items.append({"word_id": w["id"], "prompt": sentence,
                          "sub": "根据句子语境选词", "mode": "choice",
                          "options": opts, "seed": seed})
        elif dim == "recall":
            items.append({"word_id": w["id"], "prompt": w["meaning"],
                          "sub": "写出英文单词", "mode": "type", "seed": seed})
        elif dim == "spelling":
            items.append({"word_id": w["id"], "prompt": w["meaning"],
                          "sub": "听音写词（可点发音）", "mode": "type",
                          "phonetic": w.get("phonetic", ""), "seed": seed})
    return {"dim": dim, "label": DIMS[dim], "mode": mode,
            "items": _public(items), "count": len(items)}


def _word_row(db, word_id: int) -> dict | None:
    rows = db._query("SELECT id, word, meaning, example FROM words WHERE id=?", (word_id,))
    if not rows:
        return None
    return {"id": rows[0][0], "word": rows[0][1], "meaning": rows[0][2] or "",
            "example": rows[0][3] or ""}


def submit_answer(db, deck_key: str, dim: str, word_id, response: str,
                  seed: int = 0, day: str = "", quality: int = 0,
                  mode: str = "", qid: str = "") -> dict:
    """判分并落 ability_events。choice 模式按同一 seed 复算；type 模式规范化全等。"""
    import datetime
    day = day or datetime.date.today().isoformat()

    if qid or mode == "cloze":
        q = next((x for x in _cloze_items()
                  if "%s|%s" % (x["source"], x["no"]) == qid), None)
        if q is None:
            raise ValueError("完形题目不存在")
        correct = str(response).strip().upper() == q["answer"]
        db.record_ability(None, "context", correct, quality=quality,
                          mode="training:cloze", source="ability_train",
                          meta=qid)
        return {"correct": correct, "expected": q["answer"],
                "word": "", "meaning": "", "explanation": "真题完形 · %s 第%s题" % (q["source"], q["no"])}

    w = _word_row(db, word_id) if word_id else None
    if w is None:
        raise ValueError("单词不存在")
    seed = int(seed or _seed_value(word_id, dim, day))
    if mode in ("synonym", "polysemy", "pos", "word_form"):
        builder = {"synonym": _syn_item, "polysemy": _poly_item,
                   "pos": _pos_item, "word_form": _form_item}[mode]
        item = builder(db, deck_key, w, seed)
        if item is None:
            raise ValueError("该词没有对应训练题")
        expected = item["_expected"]
        if mode == "word_form":
            correct = normalize(response) == normalize(expected)
        else:
            chosen = next((o["text"] for o in item["options"]
                           if o["key"] == str(response).strip().upper()), None)
            correct = chosen == expected
        db.record_ability(word_id, dim, correct, quality=quality,
                          mode="training:%s" % mode, source="ability_train")
        return {"correct": correct, "expected": expected,
                "word": w["word"], "meaning": w["meaning"]}

    if dim == "meaning":
        opts, correct_key = _option_list(w["meaning"], _distractor_meanings(
            db, deck_key, word_id, w["meaning"]), seed)
        correct = str(response).strip().upper() == correct_key
        expected = correct_key
    elif dim == "context":
        example = w["example"]
        low = example.lower()
        if w["word"].lower() not in low:
            raise ValueError("该词没有可用例句，换一个词吧")
        opts, correct_key = _option_list(w["word"], _distractor_words(
            db, deck_key, word_id, w["word"]), seed)
        correct = str(response).strip().upper() == correct_key
        expected = correct_key
    else:
        correct = normalize(response) == normalize(w["word"])
        expected = w["word"]
    db.record_ability(word_id, dim, correct, quality=quality,
                      mode="training", source="ability_train")
    return {"correct": correct, "expected": expected, "word": w["word"],
            "meaning": w["meaning"]}


# ---------------- 阅读迁移（真实真题） ----------------

@lru_cache(maxsize=1)
def _exam_sections() -> list[dict]:
    try:
        with open(_EXAM_FILE, encoding="utf-8") as f:
            books = json.load(f)
    except Exception:
        return []
    out = []
    for b in books:
        if not isinstance(b, dict):
            continue
        for s in b.get("sections", []):
            if s.get("type") != "reading":
                continue
            out.append({"title": s.get("title") or "Reading",
                        "passage": s.get("passage") or "",
                        "questions": s.get("questions") or [],
                        "source": b.get("source") or "",
                        "year": b.get("year")})
    return out


def list_passages(limit: int = 20, offset: int = 0) -> dict:
    secs = _exam_sections()
    items = []
    for i, s in enumerate(secs[offset:offset + limit], start=offset):
        if not s["passage"] or not s["questions"]:
            continue
        items.append({"id": i, "title": s["title"], "year": s["year"],
                      "source": s["source"], "questions": len(s["questions"]),
                      "words": len(s["passage"].split())})
    return {"total": len(secs), "items": items}


def get_passage(pid: int) -> dict:
    secs = _exam_sections()
    if pid < 0 or pid >= len(secs):
        raise ValueError("阅读材料不存在")
    s = secs[pid]
    qs = []
    for q in s["questions"]:
        qs.append({"no": q.get("no"), "question": q.get("question"),
                   "options": q.get("options") or {}})
    return {"id": pid, "title": s["title"], "source": s["source"],
            "year": s["year"], "passage": s["passage"], "questions": qs}


def submit_reading(db, pid: int, question_no: int, choice: str) -> dict:
    secs = _exam_sections()
    if pid < 0 or pid >= len(secs):
        raise ValueError("阅读材料不存在")
    s = secs[pid]
    q = next((x for x in s["questions"] if str(x.get("no")) == str(question_no)), None)
    if q is None:
        raise ValueError("题目不存在")
    answer = str(q.get("answer") or "").strip().upper()
    correct = str(choice or "").strip().upper() == answer
    db.record_ability(None, "context", correct, source="reading",
                      meta=f"passage:{pid}:q{question_no}")
    return {"correct": correct, "answer": answer}
