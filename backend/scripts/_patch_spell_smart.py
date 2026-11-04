# -*- coding: utf-8 -*-
"""一次性补丁：拼写训练（生词本）选取/排序全智能化。"""
import sys

def patch(path, pairs, must_all=True):
    raw = open(path, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    ok = []
    for old, new in pairs:
        if old not in text:
            print("[MISS] %s: %r" % (path, old[:70]))
            ok.append(False)
            continue
        cnt = text.count(old)
        text = text.replace(old, new)
        ok.append(True)
        print("[OK] %s: replaced x%d" % (path, cnt))
    if must_all and not all(ok):
        print("[ABORT] %s not fully patched" % path)
        return False
    out = text.encode('utf-8-sig' if bom else 'utf-8')
    open(path, 'wb').write(out)
    print("[SAVED] %s (bom=%s)" % (path, bom))
    return True

# ---- db.py: 取词池（全量 + 记忆状态 + 最近练习时间） ----
ok1 = patch('backend/app/db.py', [
    ("""    def collected_spell_words(self, limit: int = 20) -> list[dict]:
        \"\"\"生词本拼写训练取词：词库内已收藏（完整词条 + word_id）。

        排序：未掌握优先 → 先到期优先 → 短词优先（由易到难）。
        \"\"\"
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.mnemonic, w.exam_freq FROM review_state r"
            " JOIN words w ON w.id=r.word_id WHERE r.collected=1"
            " ORDER BY (r.mastered=1), (r.due_date IS NULL), r.due_date,"
            " LENGTH(w.word), LOWER(w.word) LIMIT ?", (limit,))
        return [{"id": r[0], "word": r[1], "phonetic": r[2] or "", "meaning": r[3] or "",
                 "example": r[4] or "", "example_cn": r[5] or "", "mnemonic": r[6] or "",
                 "exam_freq": r[7] or 0} for r in rows]""",
     """    def collected_spell_words(self) -> list[dict]:
        \"\"\"生词本拼写训练取词池：词库内已收藏（完整词条 + word_id + 记忆状态）。

        含 review_state 的到期/掌握/遗忘数据与最近一次练习时间，
        由 StudyService 做智能选取与排序。
        \"\"\"
        rows = self._query(
            "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
            " w.mnemonic, w.exam_freq, r.mastered, r.due_date, r.lapses,"
            " r.consecutive_wrong, r.stability, r.reps, r.last_review"
            " FROM review_state r JOIN words w ON w.id=r.word_id"
            " WHERE r.collected=1")
        last = self._query(
            "SELECT a.word_id, MAX(ss.started_at) FROM session_answers a"
            " JOIN study_sessions ss ON ss.id=a.session_id GROUP BY a.word_id")
        last_map = {r[0]: r[1] or "" for r in last}
        out = []
        for r in rows:
            out.append({"id": r[0], "word": r[1], "phonetic": r[2] or "",
                        "meaning": r[3] or "", "example": r[4] or "",
                        "example_cn": r[5] or "", "mnemonic": r[6] or "",
                        "exam_freq": r[7] or 0, "mastered": r[8] or 0,
                        "due_date": r[9] or "", "lapses": r[10] or 0,
                        "consecutive_wrong": r[11] or 0, "stability": r[12] or 0,
                        "reps": r[13] or 0, "last_review": r[14] or "",
                        "last_practiced": last_map.get(r[0], "")})
        return out"""),
])

# ---- study.py: 常量 + 智能选取/排序 ----
ok2 = patch('backend/app/core/study.py', [
    ("""    TIER_RATIO = {0: (3, 2, 0), 1: (2, 2, 1), 2: (1, 3, 1), 3: (0, 3, 2)}""",
     """    TIER_RATIO = {0: (3, 2, 0), 1: (2, 2, 1), 2: (1, 3, 1), 3: (0, 3, 2)}

    # 拼写训练（生词本）智能选取参数
    SPELL_BASE = 20          # 默认每组卡数
    SPELL_BOOST_EXTRA = 2    # 心流好 → 多给 2 张趁热打铁
    SPELL_COOLDOWN_CAP = 14  # 连错 → 减量休息"""),
    ("""    def _start_collected_spelling(self, session_type: SessionType) -> dict:
        \"\"\"拼写训练：词源 = 生词本（词库内已收藏，word_id 完整可答题）。\"\"\"
        if session_type != SessionType.SPELLING:
            raise ValueError("生词本仅支持拼写训练")
        words = self.db.collected_spell_words(limit=20)
        if not words:
            raise ValueError("生词本还没有可拼的词，先去背单词或做题时收藏几个吧")
        plan = {"new_words": 0, "review_words": len(words),
                "total_cards": len(words), "suggest_break": False}
        sid = self.db.create_session(0, session_type.value, 0, len(words),
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        self.db.add_session_cards(sid, [(w["id"], 0, pos) for pos, w in enumerate(words)])
        card_list = [self._card_item(w, True, set()) for w in words]
        return {
            "session_id": sid,
            "deck_key": "collected",
            "session_type": session_type.value,
            "plan": plan,
            "flow_state": self._flow_state().value,
            "cards": card_list,
            "card_count": len(card_list),
        }""",
     """    def _spell_diff(self, w: dict) -> float:
        \"\"\"拼写难度分：分层权重 + 长度（越大越难）。\"\"\"
        from ..vocab_features import tier_of as _tier_of
        _TIER = {"basic": 0, "core": 1, "advanced": 2}
        t = _TIER.get(_tier_of(w["word"]), 1)
        return t * 100 + len(w["word"]) * 4

    def _spell_priority(self, w: dict, today: datetime.date) -> float:
        \"\"\"选取优先级：复习价值（到期/易忘/低稳定性/低频见过）− 近期练习惩罚。\"\"\"
        score = 0.0
        due = (w.get("due_date") or "").strip()
        if due:
            try:
                days = (today - datetime.date.fromisoformat(due)).days
            except ValueError:
                days = 0
            if days > 0:
                score += min(60, 10 + days * 4)      # 逾期越久越该先练
            elif days == 0:
                score += 20                          # 今天到期
            else:
                score -= min(30, -days * 2)          # 还没到期往后放
        if w.get("mastered"):
            score -= 45                              # 已掌握 → 降权
        lapses = int(w.get("lapses") or 0)
        if lapses:
            score += min(30, lapses * 8)             # 反复忘的词优先
        cw = int(w.get("consecutive_wrong") or 0)
        if cw:
            score += min(20, cw * 6)                 # 最近连错优先
        st = float(w.get("stability") or 0)
        if st and st < 5:
            score += 12                              # FSRS 低稳定性 = 易忘
        if int(w.get("reps") or 0) <= 1:
            score += 10                              # 只见过一次，趁热练
        score += min(10, int(w.get("exam_freq") or 0) * 1.0)  # 真题高频小加成
        lp = (w.get("last_practiced") or "").strip()
        if lp:
            try:
                d = (today - datetime.datetime.fromisoformat(lp).date()).days
            except ValueError:
                d = 999
            if d <= 0:
                score -= 60                          # 今天刚练过，避免重复
            elif d < 3:
                score -= 30
            elif d < 7:
                score -= 12
        return score

    def _start_collected_spelling(self, session_type: SessionType) -> dict:
        \"\"\"拼写训练：词源 = 生词本，选取/排序全智能。

        选取：到期/易忘/低稳定性/高频优先，刚练过的降权；心流好(BOOST)多给几张，
             连错(COOLDOWN)减量且偏向简单词。
        排序：热身短词起步 → 由易到难，高危易忘词小幅前移。
        \"\"\"
        if session_type != SessionType.SPELLING:
            raise ValueError("生词本仅支持拼写训练")
        pool = self.db.collected_spell_words()
        if not pool:
            raise ValueError("生词本还没有可拼的词，先去背单词或做题时收藏几个吧")
        today = self.today_fn()
        flow = self._flow_state()

        # ---- 智能选取：按优先级分排序取前 N 张 ----
        n = self.SPELL_BASE
        if flow == FlowState.BOOST:
            n += self.SPELL_BOOST_EXTRA
        elif flow == FlowState.COOLDOWN:
            n = min(n, self.SPELL_COOLDOWN_CAP)
        ranked = sorted(pool, key=lambda w: (
            -(self._spell_priority(w, today)
              + (self._spell_diff(w) * 0.05 if flow == FlowState.BOOST else 0)
              - (self._spell_diff(w) * 0.05 if flow == FlowState.COOLDOWN else 0)),
            self._spell_diff(w), w["word"]))
        selected = ranked[:min(n, len(ranked))]

        # ---- 智能排序：热身短词起步 → 由易到难，高危易忘词小幅前移 ----
        ordered = sorted(selected, key=lambda w: (
            self._spell_diff(w)
            - (12 if (int(w.get("lapses") or 0) > 0 or int(w.get("consecutive_wrong") or 0) > 0) else 0),
            w["word"]))

        plan = {"new_words": 0, "review_words": len(ordered),
                "total_cards": len(ordered), "suggest_break": flow == FlowState.COOLDOWN}
        sid = self.db.create_session(0, session_type.value, 0, len(ordered),
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        self.db.add_session_cards(sid, [(w["id"], 0, pos) for pos, w in enumerate(ordered)])
        card_list = [self._card_item(w, True, set()) for w in ordered]
        return {
            "session_id": sid,
            "deck_key": "collected",
            "session_type": session_type.value,
            "plan": plan,
            "flow_state": flow.value,
            "cards": card_list,
            "card_count": len(card_list),
        }"""),
])

sys.exit(0 if (ok1 and ok2) else 1)
