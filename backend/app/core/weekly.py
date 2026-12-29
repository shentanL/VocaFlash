# -*- coding: utf-8 -*-
"""每周测评（2026-12）：周一到周日为一个周期；周日开放；逾期未完成锁正常学习。

业务口径（与前端/测试共用）：
- 资格：本周内 is_formal=1 且 event_type 属于正式学习(first_learn/formal_review/legacy)
  的作答，按词取本周最后一次有效质量；最后一次 quality<=4 才入池（5=Easy 排除）。
- 词汇输入 Section A：一个词一题（中文释义 → 输入英文单词），每题 60 秒，服务端截止时间。
- 翻译 Section B：5 道英译中 + 5 道中译英，无时限，只用本周合格词池。
- 快照不可变；刷新/重登续答；到期自动判未答；提交后解锁（与分数无关）。
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Callable

# 全进程共享锁：router 每次请求都会创建新的 service 实例，实例级 RLock 互不共享
_PROCESS_LOCK = threading.RLock()

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None

DEFAULT_TZ = None  # 默认跟随机器本地时区；VOCAFLASH_TZ 可显式覆盖
VOCAB_LIMIT_SECONDS = 60
CHECKPOINT_EVERY = 25
USER_KEY = "local"
QUALITY_LABEL = {1: "Completely Forgotten", 2: "Difficult", 3: "Some Difficulty",
                 4: "Normal Recall", 5: "Easy"}


def _tz(name):
    if not name:
        return datetime.now().astimezone().tzinfo
    if ZoneInfo is None:
        raise ValueError("当前 Python 缺少 zoneinfo，无法解析时区: " + str(name))
    try:
        return ZoneInfo(name)
    except Exception as e:
        raise ValueError("无法解析 VOCAFLASH_TZ 时区: " + str(name)) from e


def _norm_en(s: str) -> str:
    # D9：拼写大小写严格，仅去首尾空白并压缩连续空格
    return re.sub(r"\s+", " ", (s or "").strip())


def _word_key(s: object) -> str:
    """周测去重键：同一英文词（忽略大小写/首尾空白）整场只出现一次。"""
    return re.sub(r"\s+", " ", str(s or "").strip()).lower()


def _norm_zh(s: str) -> str:
    s = (s or "").strip()
    try:
        import zhconv  # type: ignore
        s = zhconv.convert(s, "zh-hans")
    except Exception:
        pass
    return re.sub(r"[\s，。；;、,\.!\?！？：:（）()\[\]【】\"'“”‘’]", "", s)


def accepted_meanings(meaning: str) -> list[str]:
    m = meaning or ""
    m = re.sub(r"\([^)]*\)|\[[^\]]*\]|（[^）]*）|【[^】]*】", "；", m)
    out = []
    for part in re.split(r"[；;\n]", m):
        part = re.sub(r"^\s*(n|v|vt|vi|adj|adv|prep|conj|pron|num|art|aux|int)\.\s*",
                      "", part.strip(), flags=re.I)
        for t in re.split(r"[，,/|]", part):
            t = t.strip()
            if not t or not re.search(r"[\u4e00-\u9fff]", t):
                continue
            if t not in out:
                out.append(t)
            # 常见词尾变体：…的 / …地 / …得
            if len(t) > 1 and t[-1] in "的地得" and t[:-1] not in out:
                out.append(t[:-1])
    return out[:24]


def grade_answer(section: str, direction: str, prompt_word: str,
                 meaning: str, response: str) -> tuple[bool, str]:
    resp = (response or "").strip()
    if section == "vocab":
        ok = _norm_en(resp) == _norm_en(prompt_word)
        return ok, ("" if ok else "拼写错误")
    if direction == "en_to_zh":
        ans = _norm_zh(resp)
        if not ans:
            return False, "未作答"
        for term in accepted_meanings(meaning):
            t = _norm_zh(term)
            if not t:
                continue
            if ans == t:
                return True, ""
            # 允许短多义组合，不接受长句/列表里碰巧包含答案
            if len(t) >= 2 and t in ans and len(ans) <= max(len(t) + 4, int(len(t) * 1.8)):
                idx = ans.find(t)
                if idx > 0 and re.search(r"(不|没|未|非|无|别|莫)(是|有|会|能|要)?$", ans[:idx]):
                    continue
                return True, ""
            # 同义近形词（如 显示器/显示屏）至少共享 2 个开头汉字，接受其中一个常见义项
            if len(t) >= 2 and len(ans) >= 2:
                common = 0
                for ca, cb in zip(ans, t):
                    if ca == cb:
                        common += 1
                    else:
                        break
                if common >= 2:
                    return True, ""
        return False, "词义不匹配"
    if direction == "zh_to_en":
        ok = _norm_en(resp) == _norm_en(prompt_word)
        return ok, ("" if ok else "英文拼写/词形错误")
    return False, "未知题型"


class WeeklyAssessmentService:
    def __init__(self, db, now_fn: Callable[[], datetime] | None = None,
                 tz_name: str | None = None, user_key: str = USER_KEY):
        import os
        self.db = db
        self.tz_name = tz_name or os.environ.get("VOCAFLASH_TZ") or "local"
        self.tz = _tz(None if self.tz_name == "local" else self.tz_name)
        self.user_key = user_key
        self._now_fn = now_fn or (lambda: datetime.now(self.tz))
        self._lock = _PROCESS_LOCK

    # ---------- 时间与周期 ----------
    def now(self) -> datetime:
        n = self._now_fn()
        if n.tzinfo is None:
            n = n.replace(tzinfo=self.tz)
        return n.astimezone(self.tz)

    @staticmethod
    def week_bounds(d: datetime | str) -> tuple[str, str]:
        if isinstance(d, str):
            d = datetime.fromisoformat(d[:10])
        monday = d.date() - timedelta(days=d.weekday())
        return monday.isoformat(), (monday + timedelta(days=6)).isoformat()

    def _is_sunday(self) -> bool:
        return self.now().weekday() == 6

    # ---------- 资格计算（纯确定 + 可测试） ----------
    def eligible_words(self, week_start: str, week_end: str) -> list[dict]:
        base_sql = ("SELECT a.word_id, w.word, w.meaning, a.quality,"
                    " COALESCE(NULLIF(a.answered_at,''), s.started_at) AS ts, a.id"
                    " FROM session_answers a JOIN study_sessions s ON s.id=a.session_id"
                    " JOIN words w ON w.id=a.word_id"
                    " WHERE a.is_formal=1"
                    " AND a.event_type IN ('first_learn','formal_review','legacy')")
        rows = self.db._query(base_sql +
            " AND substr(COALESCE(NULLIF(a.answered_at,''), s.started_at),1,10) BETWEEN ? AND ?"
            " ORDER BY ts ASC, a.id ASC", (week_start, week_end))
        latest = {}
        for wid, word, meaning, quality, ts, aid in rows:
            latest[int(wid)] = {"word_id": int(wid), "word": word or "",
                                "meaning": meaning or "", "quality": int(quality or 0),
                                "answered_at": ts or "", "answer_id": int(aid)}
        # D2 carry-in：上一周开测后新学的词顺延进本周池（本周 judgments 覆盖更旧的 carry 记录）
        prev_monday = datetime.fromisoformat(week_start).date() - timedelta(days=7)
        prev_start, prev_end = prev_monday.isoformat(), (prev_monday + timedelta(days=6)).isoformat()
        prev_a = self._get_assessment(prev_start)
        cutoff = (prev_a or {}).get("freeze_at") or ""
        if cutoff:
            carry_rows = self.db._query(base_sql +
                " AND substr(COALESCE(NULLIF(a.answered_at,''), s.started_at),1,10) BETWEEN ? AND ?"
                " AND COALESCE(NULLIF(a.answered_at,''), s.started_at) > ?"
                " ORDER BY ts ASC, a.id ASC", (prev_start, prev_end, cutoff))
            carry = {}
            for wid, word, meaning, quality, ts, aid in carry_rows:
                # 同一词多次冻结后作答：取最后一条；不能拿到第一条就停
                carry[int(wid)] = {"word_id": int(wid), "word": word or "",
                                   "meaning": meaning or "", "quality": int(quality or 0),
                                   "answered_at": ts or "", "answer_id": int(aid),
                                   "origin_week": prev_start, "carried_in": True}
            for wid, rec in carry.items():
                if wid not in latest:
                    latest[wid] = rec
        eligible = [v for v in latest.values() if 0 <= v["quality"] <= 4]
        # 难度优先（1→4） + 确定性散列，避免可预测但不改资格/总数
        for v in eligible:
            v["order_key"] = hashlib.sha256(
                f"{week_start}:{v['word_id']}".encode()).hexdigest()[:12]
        eligible.sort(key=lambda x: (x["quality"], x["order_key"]))
        # 同一英文词可能来自不同词库/词条（word_id 不同但拼写相同）：整场周测只保留一个。
        seen_words: set[str] = set()
        unique: list[dict] = []
        for v in eligible:
            wk = _word_key(v.get("word"))
            if not wk or wk in seen_words:
                continue
            seen_words.add(wk)
            unique.append(v)
        return unique

    # ---------- 周期状态 / 锁定 ----------
    def _get_assessment(self, week_start: str) -> dict | None:
        rows = self.db._query(
            "SELECT id, user_key, week_start, week_end, timezone, status, created_at,"
            " started_at, submitted_at, total_questions, score, snapshot_json, report_json, freeze_at"
            " FROM weekly_assessments WHERE user_key=? AND week_start=?",
            (self.user_key, week_start))
        if not rows:
            return None
        r = rows[0]
        return {"id": r[0], "user_key": r[1], "week_start": r[2], "week_end": r[3],
                "timezone": r[4], "status": r[5], "created_at": r[6],
                "started_at": r[7], "submitted_at": r[8],
                "total_questions": r[9], "score": r[10],
                "snapshot_json": r[11], "report_json": r[12], "freeze_at": r[13] if len(r) > 13 else ""}

    def _create_empty_completed(self, week_start: str, week_end: str):
        with self._lock:
            existing = self._get_assessment(week_start)
            if existing:
                return existing
            now_iso = self.now().isoformat(timespec="seconds")
            report = self._build_report([], week_start, week_end, empty=True)
            cur = self.db._execute(
                "INSERT OR IGNORE INTO weekly_assessments(user_key, week_start, week_end,"
                " timezone, status, created_at, started_at, submitted_at, total_questions,"
                " score, snapshot_json, report_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (self.user_key, week_start, week_end, self.tz_name, "completed",
                 now_iso, now_iso, now_iso, 0, 0,
                 json.dumps({"week_start": week_start, "week_end": week_end,
                             "eligible": [], "empty": True}, ensure_ascii=False),
                 json.dumps(report, ensure_ascii=False)))
            self.db._commit()
            return self._get_assessment(week_start)

    def status(self) -> dict:
        today = self.now().date().isoformat()
        cur_start, cur_end = self.week_bounds(today)
        prev_monday = datetime.fromisoformat(cur_start).date() - timedelta(days=7)
        prev_start, prev_end = prev_monday.isoformat(), (prev_monday + timedelta(days=6)).isoformat()
        prev_a = self._get_assessment(prev_start)
        prev_eligible = self._merge_remediation(self.eligible_words(prev_start, prev_end))
        prev_complete = bool(prev_a and prev_a["status"] == "completed")
        if not prev_complete and prev_eligible and len(prev_eligible) == 0:
            prev_a = self._create_empty_completed(prev_start, prev_end)
            prev_complete = True
        overdue = bool(prev_eligible) and not prev_complete
        cur_eligible = self._merge_remediation(self.eligible_words(cur_start, cur_end))
        cur_a = self._get_assessment(cur_start)
        is_sunday = self._is_sunday()
        # 只读 status() 不再写入空 completed：周日打开首页冻结周测会导致当天后续学习词永久漏测
        available = None
        if overdue:
            available = {"week_start": prev_start, "week_end": prev_end,
                         "overdue": True, "eligible_count": len(prev_eligible),
                         "assessment": prev_a}
        elif is_sunday:
            available = {"week_start": cur_start, "week_end": cur_end,
                         "overdue": False, "eligible_count": len(cur_eligible),
                         "assessment": cur_a}
        return {
            "today": today, "timezone": self.tz_name,
            "week_start": cur_start, "week_end": cur_end,
            "sunday": is_sunday, "locked": bool(overdue),
            "current_week_eligible": len(cur_eligible),
            "previous_week": {"week_start": prev_start, "week_end": prev_end,
                              "eligible_count": len(prev_eligible),
                              "completed": prev_complete,
                              "overdue": bool(overdue)},
            "available": available,
            "next_available": None if (available or overdue) else (
                (datetime.fromisoformat(cur_end).date() + timedelta(days=1)).isoformat()),
        }

    def is_locked(self) -> bool:
        return bool(self.status()["locked"])

    def _open_remediation(self) -> list[dict]:
        rows = self.db._query(
            "SELECT r.word_id, w.word, w.meaning FROM weekly_remediation r"
            " JOIN words w ON w.id=r.word_id WHERE r.user_key=? AND r.state='open'"
            " ORDER BY r.last_failed_week ASC, r.word_id ASC", (self.user_key,))
        out = []
        for wid, word, meaning in rows:
            out.append({"word_id": int(wid), "word": word or "", "meaning": meaning or "",
                        "quality": 1, "answered_at": "", "answer_id": 0,
                        "remediation": True})
        return out

    def _merge_remediation(self, eligible: list[dict]) -> list[dict]:
        out = list(eligible)
        seen = {e["word_id"] for e in out}
        by_text = {_word_key(e.get("word")): e for e in out}
        for rem in self._open_remediation():
            if rem["word_id"] in seen:
                for e in out:
                    if e["word_id"] == rem["word_id"]:
                        e["remediation"] = True
                continue
            wk = _word_key(rem.get("word"))
            if wk and wk in by_text:
                # 同一单词已在池中（另一个 word_id）：不重复出题，只标记补救属性
                by_text[wk]["remediation"] = True
                seen.add(rem["word_id"])
                continue
            out.append(rem); seen.add(rem["word_id"]); by_text.setdefault(wk, rem)
        return out

    def remediation(self) -> list[dict]:
        rows = self.db._query(
            "SELECT r.word_id, w.word, w.meaning, r.state, r.first_failed_week,"
            " r.last_failed_week, r.fail_count, r.consecutive_passes, r.cleared_week"
            " FROM weekly_remediation r JOIN words w ON w.id=r.word_id"
            " WHERE r.user_key=? ORDER BY r.state ASC, r.fail_count DESC, r.word_id", (self.user_key,))
        keys = ("word_id", "word", "meaning", "state", "first_failed_week", "last_failed_week",
                "fail_count", "consecutive_passes", "cleared_week")
        return [dict(zip(keys, r)) for r in rows]

    # ---------- 启动 / 快照 ----------
    def _select_translation(self, eligible: list[dict]) -> tuple[list[dict], list[dict]]:
        n = len(eligible)
        if n == 0:
            return [], []
        # 独立确定性 shuffle，减少两方向重复
        base = sorted(eligible, key=lambda x: hashlib.sha256(
            f"trans:{x['word_id']}".encode()).hexdigest())
        en = [base[i % n] for i in range(5)]
        if n >= 10:
            zh_pool = base[5:]
            zh = [zh_pool[i % len(zh_pool)] for i in range(5)]
        else:
            zh = [base[(5 + i) % n] for i in range(5)] if n > 5 else base[:5]
        return en, zh

    def start(self, week_start: str | None = None) -> dict:
        st = self.status()
        if week_start is None:
            av = st.get("available")
            if not av:
                raise ValueError("本周测评尚未开放（周日开放）")
            week_start = av["week_start"]
        with self._lock:
            existing = self._get_assessment(week_start)
            if existing:
                return self.state(existing["id"])
            week_end = (datetime.fromisoformat(week_start).date() + timedelta(days=6)).isoformat()
            eligible = self._merge_remediation(self.eligible_words(week_start, week_end))
            if not eligible:
                a = self._create_empty_completed(week_start, week_end)
                return self.state(a["id"])
            now = self.now()
            now_iso = now.isoformat(timespec="seconds")
            freeze_at = now.strftime("%Y-%m-%d %H:%M:%S")
            n = len(eligible)
            t = n
            start_c2e = (hashlib.sha256(week_start.encode()).digest()[0] % 2 == 0)
            dirs = ["zh_to_en" if ((i % 2 == 0) == start_c2e) else "en_to_zh" for i in range(t)]
            items = []
            odd_extra = None
            # 每个单词整场只出一道题（不再为奇数补题重复首词，避免同一单词出现两次）
            for i, e in enumerate(eligible):
                items.append((e, dirs[i], 1.0))
            snapshot = {"week_start": week_start, "week_end": week_end,
                        "timezone": self.tz_name, "eligible": eligible,
                        "generated_at": now_iso, "format_version": 3,
                        "freeze_at": freeze_at, "odd_extra_word_id": odd_extra,
                        "words_total": n}
            cur = self.db._execute(
                "INSERT OR IGNORE INTO weekly_assessments(user_key, week_start, week_end,"
                " timezone, status, created_at, started_at, total_questions,"
                " snapshot_json, freeze_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (self.user_key, week_start, week_end, self.tz_name, "in_progress",
                 now_iso, now_iso, t,
                 json.dumps(snapshot, ensure_ascii=False), freeze_at))
            self.db._commit()
            a = self._get_assessment(week_start)
            # 并发保护：如果另一个请求已经建好，直接用现有快照，不重建题目
            qn = self.db._query(
                "SELECT COUNT(*) FROM weekly_questions WHERE assessment_id=?", (a["id"],))[0][0]
            if qn:
                return self.state(a["id"])
            seq = 0
            for e, direction, weight in items:
                seq += 1
                if direction == "zh_to_en":
                    self.db._execute(
                        "INSERT INTO weekly_questions(assessment_id, seq, section, direction,"
                        " word_id, prompt, answer_json) VALUES(?,?,?,?,?,?,?)",
                        (a["id"], seq, "vocab", "zh_to_en", e["word_id"], e["meaning"],
                         json.dumps({"word": e["word"], "accepted_en": [e["word"]],
                                     "quality": e["quality"], "weight": weight,
                                     "remediation": bool(e.get("remediation")),
                                     "carried_in": bool(e.get("carried_in"))}, ensure_ascii=False)))
                else:
                    self.db._execute(
                        "INSERT INTO weekly_questions(assessment_id, seq, section, direction,"
                        " word_id, prompt, answer_json) VALUES(?,?,?,?,?,?,?)",
                        (a["id"], seq, "translation", "en_to_zh", e["word_id"], e["word"],
                         json.dumps({"word": e["word"],
                                     "accepted_zh": accepted_meanings(e["meaning"]),
                                     "quality": e["quality"], "weight": weight,
                                     "remediation": bool(e.get("remediation")),
                                     "carried_in": bool(e.get("carried_in"))}, ensure_ascii=False)))
            self.db._commit()
            return self.state(a["id"])

    # ---------- 状态与计时 ----------
    def _question_dict(self, r, reveal_answer=False) -> dict:
        q = {"id": r[0], "seq": r[1], "section": r[2], "direction": r[3],
             "prompt": r[4], "status": r[7], "answered": bool(r[6]),
             "time_limit": VOCAB_LIMIT_SECONDS if r[2] == "vocab" else None}
        started, deadline = r[5], r[8]
        if deadline is not None:
            q["deadline_ts"] = float(deadline)
            q["remaining_seconds"] = max(0.0, round(float(deadline) - self.now().timestamp(), 1))
        else:
            q["deadline_ts"] = None
            q["remaining_seconds"] = None
        if started is not None:
            q["started_ts"] = float(started)
        if reveal_answer:
            q["feedback"] = r[11] or ""
            q["correct"] = bool(r[10]) if r[10] >= 0 else None
            q["response"] = r[12] or ""
        elif r[2] == "vocab":
            # 全盲拼写：只下发字母格数量，不显示任何提示字母，也不下发完整答案
            try:
                meta = json.loads(r[13] or "{}")
                w = str(meta.get("word") or "")
                q["letter_pattern"] = [{"ch": "", "pre": False} for _ in w]
                q["letter_length"] = len(w)
                q["spell_mode"] = "blind"
            except Exception:
                q["letter_pattern"] = []
                q["letter_length"] = 0
        return q

    def _qrows(self, aid: int) -> list[tuple]:
        return self.db._query(
            "SELECT id, seq, section, direction, prompt, started_ts, answered, status,"
            " deadline_ts, word_id, correct, feedback, response, answer_json, score, answered_ts,"
            " paused, remaining_ms"
            " FROM weekly_questions WHERE assessment_id=? ORDER BY seq", (aid,))

    def _activate_next(self, aid: int, now_ts: float):
        rows = self.db._query(
            "SELECT id, seq, section, started_ts, deadline_ts FROM weekly_questions"
            " WHERE assessment_id=? AND answered=0 ORDER BY seq LIMIT 1", (aid,))
        if not rows:
            return None
        qid, seq, section, started, deadline = rows[0]
        if started is None:
            started = now_ts
            deadline = now_ts + VOCAB_LIMIT_SECONDS if section == "vocab" else None
            self.db._execute(
                "UPDATE weekly_questions SET started_ts=?, deadline_ts=?, paused=0, remaining_ms=NULL WHERE id=?",
                (started, deadline, qid))
            self.db._commit()
        return qid

    def _resume_paused(self, aid: int) -> None:
        """用户重新进入测评：从上次退出时保存的剩余时间继续，而不是重新给 60 秒。"""
        rows = self.db._query(
            "SELECT id, section, remaining_ms FROM weekly_questions"
            " WHERE assessment_id=? AND answered=0 AND paused=1 ORDER BY seq LIMIT 1", (aid,))
        if not rows:
            return
        qid, section, rem_ms = rows[0]
        now_ts = self.now().timestamp()
        rem = max(0.0, float(rem_ms or 0))
        if section == "vocab":
            if rem <= 0:
                self.db._execute(
                    "UPDATE weekly_questions SET answered=1, status='timeout', correct=0,"
                    " score=0, feedback='超时未作答', answered_ts=?, response='', paused=0, remaining_ms=NULL WHERE id=?",
                    (now_ts, qid))
                self.db._commit()
                self._activate_next(aid, now_ts)
                return
            self.db._execute(
                "UPDATE weekly_questions SET paused=0, started_ts=?, deadline_ts=?, remaining_ms=NULL WHERE id=?",
                (now_ts, now_ts + rem / 1000.0, qid))
        else:
            self.db._execute("UPDATE weekly_questions SET paused=0, remaining_ms=NULL WHERE id=?", (qid,))
        self.db._commit()

    def pause(self, assessment_id: int) -> dict:
        """兼容旧前端：暂停已废弃。计时从发题开始，离开页面不会停表。"""
        return {"ok": True, "paused": False, "deprecated": True}

    def _expire_and_activate(self, aid: int) -> None:
        now_ts = self.now().timestamp()
        while True:
            rows = self.db._query(
                "SELECT id, section, started_ts, deadline_ts, paused FROM weekly_questions"
                " WHERE assessment_id=? AND answered=0 ORDER BY seq LIMIT 1", (aid,))
            if not rows:
                return
            qid, section, started, deadline, paused = rows[0]
            if paused:
                return
            if started is None:
                self._activate_next(aid, now_ts)
                return
            if section == "vocab" and deadline is not None and now_ts > float(deadline):
                self.db._execute(
                    "UPDATE weekly_questions SET answered=1, status='timeout', correct=0,"
                    " score=0, feedback='超时未作答', answered_ts=?, response='' WHERE id=?",
                    (float(deadline), qid))
                self.db._commit()
                # N-4：若第 25/50… 题因超时结束，停在场外 checkpoint，不提前激活下一题
                _c = self.db._query(
                    "SELECT COUNT(*), SUM(answered) FROM weekly_questions WHERE assessment_id=?",
                    (aid,))[0]
                _total, _ansd = int(_c[0] or 0), int(_c[1] or 0)
                if not (_ansd > 0 and _ansd % CHECKPOINT_EVERY == 0 and _ansd < _total):
                    self._activate_next(aid, now_ts)
                return
            return

    def state(self, assessment_id: int) -> dict:
        a = self.db._query(
            "SELECT id, week_start, week_end, timezone, status, total_questions, score,"
            " submitted_at, report_json FROM weekly_assessments WHERE id=?",
            (assessment_id,))
        if not a:
            raise ValueError("测评不存在")
        aid, ws, we, tz, status, total, score, submitted, report_json = a[0]
        checkpoint = False
        if status != "completed":
            self._resume_paused(aid)
            _pre = self.db._query(
                "SELECT COUNT(*), SUM(answered) FROM weekly_questions WHERE assessment_id=?", (aid,))[0]
            _total, _answered = int(_pre[0] or 0), int(_pre[1] or 0)
            _next = self.db._query(
                "SELECT started_ts FROM weekly_questions WHERE assessment_id=? AND answered=0"
                " ORDER BY seq LIMIT 1", (aid,))
            if (_next and _next[0][0] is None and _answered > 0
                    and _answered % CHECKPOINT_EVERY == 0 and _answered < _total):
                checkpoint = True
            else:
                self._expire_and_activate(aid)
        rows = self._qrows(aid)
        rep = json.loads(report_json) if report_json else None
        if rep and status == "completed":
            rep = self._with_full_weak(rep, rows)
        cur = None
        if not checkpoint:
            for r in rows:
                if not r[6]:
                    cur = self._question_dict(r)
                    break
        if status != "completed" and cur is None:
            # 所有题已答：等待用户确认提交
            pass
        sections = {
            "vocab": {"total": 0, "answered": 0},
            "en_to_zh": {"total": 0, "answered": 0},
            "zh_to_en": {"total": 0, "answered": 0},
        }
        for r in rows:
            key = "vocab" if r[2] == "vocab" else r[3]
            if key in sections:
                sections[key]["total"] += 1
                if r[6]:
                    sections[key]["answered"] += 1
        return {
            "assessment_id": aid, "week_start": ws, "week_end": we, "timezone": tz,
            "status": status, "total_questions": total, "score": score,
            "submitted_at": submitted,
            "answered_count": sum(1 for r in rows if r[6]), "sections": sections,
            "current": cur, "all_done": (cur is None and not checkpoint) if status != "completed" else True,
            "checkpoint": checkpoint, "checkpoint_every": CHECKPOINT_EVERY,
            "report": rep,
            "server_now": self.now().isoformat(timespec="seconds"),
        }

    # ---------- 作答 ----------
    def answer(self, assessment_id: int, question_id: int, response: str) -> dict:
        with self._lock:
            a = self.db._query(
                "SELECT status FROM weekly_assessments WHERE id=?", (assessment_id,))
            if not a:
                raise ValueError("测评不存在")
            if a[0][0] == "completed":
                return {"already_completed": True, "state": self.state(assessment_id)}
            # 已答过同一题：幂等返回，不重复计分
            prev = self.db._query(
                "SELECT answered, correct, feedback, answer_json FROM weekly_questions"
                " WHERE id=? AND assessment_id=?", (question_id, assessment_id))
            if not prev:
                raise ValueError("题目不存在")
            if prev[0][0]:
                return {"duplicate": True, "state": self.state(assessment_id)}
            now_ts = self.now().timestamp()
            row = self.db._query(
                "SELECT id, section, direction, word_id, prompt, answer_json, deadline_ts,"
                " started_ts, answered FROM weekly_questions WHERE id=? AND assessment_id=?",
                (question_id, assessment_id))[0]
            qid, section, direction, wid, prompt, answer_json, deadline, started, answered = row
            if answered:
                return {"duplicate": True, "state": self.state(assessment_id)}
            curq = self.db._query(
                "SELECT id FROM weekly_questions WHERE assessment_id=? AND answered=0"
                " ORDER BY seq LIMIT 1", (assessment_id,))
            if not curq:
                raise ValueError("没有待作答题")
            # 先处理当前题超时；若用户提交的是已经过期的当前题，按 timeout 返回
            if curq[0][0] == qid and section == "vocab" and deadline is not None \
                    and now_ts > float(deadline):
                self.db._execute(
                    "UPDATE weekly_questions SET answered=1, status='timeout', correct=0,"
                    " score=0, feedback='超时未作答', response='', answered_ts=? WHERE id=?",
                    (float(deadline), qid))
                self.db._commit()
                self._activate_next(assessment_id, now_ts)
                return {"timed_out": True, "correct": False, "state": self.state(assessment_id)}
            self._expire_and_activate(assessment_id)
            # 超时自动推进后，只允许回答当前活动题
            curq2 = self.db._query(
                "SELECT id FROM weekly_questions WHERE assessment_id=? AND answered=0"
                " ORDER BY seq LIMIT 1", (assessment_id,))
            if curq2 and curq2[0][0] != qid:
                raise ValueError("只能回答当前活动题目")
            meta = json.loads(answer_json or "{}")
            word = meta.get("word", "")
            meaning = prompt if section == "vocab" else ""
            if section == "translation" and direction == "zh_to_en":
                meaning = prompt
            # en_to_zh 需要该词原释义：从 words 取（快照词池合格词）
            if section == "translation" and direction == "en_to_zh":
                wrow = self.db._query("SELECT meaning FROM words WHERE id=?", (wid,))
                meaning = wrow[0][0] if wrow else ""
            if section == "vocab":
                # prompt 是中文释义，词条标准形在 meta；判分用 canonical word
                meaning = prompt
            ok, fb = grade_answer(section, direction, word, meaning, response)
            self.db._execute(
                "UPDATE weekly_questions SET answered=1, status='answered', response=?,"
                " correct=?, score=?, feedback=?, answered_ts=? WHERE id=?",
                ((response or "")[:500], 1 if ok else 0, 1.0 if ok else 0.0,
                 fb, now_ts, qid))
            self.db._commit()
            _cnt = self.db._query(
                "SELECT COUNT(*), SUM(answered) FROM weekly_questions WHERE assessment_id=?",
                (assessment_id,))[0]
            _answered = int(_cnt[1] or 0)
            _total = int(_cnt[0] or 0)
            if not (_answered > 0 and _answered % CHECKPOINT_EVERY == 0 and _answered < _total):
                self._activate_next(assessment_id, now_ts)
            return {"correct": ok, "feedback": fb, "question_id": qid,
                    "state": self.state(assessment_id)}

    def continue_after_checkpoint(self, assessment_id: int) -> dict:
        with self._lock:
            a = self.db._query("SELECT status FROM weekly_assessments WHERE id=?", (assessment_id,))
            if not a:
                raise ValueError("测评不存在")
            if a[0][0] != "completed":
                self._activate_next(assessment_id, self.now().timestamp())
            return self.state(assessment_id)

    # ---------- 报告 / 提交 ----------
    def _weak_entries(self, rows: list) -> list:
        """所有未通过单词（按词去重，同词多题取最差；带释义），不截断。"""
        weak = []
        for r in rows:
            qid, seq, section, direction, prompt, started, answered, status, deadline, wid, cor, fb, resp, aj, score, ats, _paused, _rem = r
            meta = {}
            try:
                meta = json.loads(aj or "{}")
            except Exception:
                pass
            if cor != 1:
                weak.append({"word_id": wid, "word": meta.get("word", ""),
                             "quality": meta.get("quality"),
                             "section": section, "direction": direction,
                             "prompt": prompt, "response": resp or "",
                             "status": status, "feedback": fb or "",
                             "wrongness": 1 if status == "timeout" else 0})
        wmap = {}
        for w in weak:
            k = w["word_id"]
            if k not in wmap or (w["quality"] or 9) < (wmap[k]["quality"] or 9):
                wmap[k] = w
        out = sorted(wmap.values(),
                     key=lambda x: (x.get("quality") or 9, x.get("word", "")))
        ids = sorted({int(w["word_id"]) for w in out if w.get("word_id") is not None})
        means = {}
        for i in range(0, len(ids), 500):
            chunk = ids[i:i + 500]
            ph = ",".join("?" for _ in chunk)
            for wid, mean in self.db._query(
                    f"SELECT id, meaning FROM words WHERE id IN ({ph})", tuple(chunk)):
                means[int(wid)] = mean or ""
        for w in out:
            w["meaning"] = means.get(w.get("word_id"), "")
            w["priority"] = "P0" if w.get("quality") == 1 else (
                "P1" if w.get("quality") == 2 else "P2")
        return out

    def _with_full_weak(self, report: dict, rows: list) -> dict:
        """旧报告只存了前 50 个薄弱词：从题目行重新补全全部未通过单词。"""
        if not report:
            return report
        weak_unique = self._weak_entries(rows)
        rep = dict(report)
        rep["weak_vocabulary"] = weak_unique
        rep["weak_vocabulary_total"] = len(weak_unique)
        rep["format_version"] = 3
        return rep

    def _build_report(self, rows: list, week_start: str, week_end: str,
                      empty: bool = False) -> dict:
        total = len(rows)
        correct = sum(1 for r in rows if r[10] == 1)
        incorrect = sum(1 for r in rows if r[6] and r[10] != 1 and r[7] != "timeout")
        timeout = sum(1 for r in rows if r[7] == "timeout")
        sections = {"vocab": {"correct": 0, "total": 0},
                    "en_to_zh": {"correct": 0, "total": 0},
                    "zh_to_en": {"correct": 0, "total": 0}}
        spelling_mistakes = 0
        meaning_confusion = 0
        for r in rows:
            qid, seq, section, direction, prompt, started, answered, status, deadline, wid, cor, fb, resp, aj, score, ats, _paused, _rem = r
            key = "vocab" if section == "vocab" else direction
            if key in sections:
                sections[key]["total"] += 1
                if cor == 1:
                    sections[key]["correct"] += 1
            if section == "vocab" and cor != 1 and (resp or "").strip():
                spelling_mistakes += 1
            if section == "translation" and cor != 1 and (resp or "").strip():
                meaning_confusion += 1
        weak_unique = self._weak_entries(rows)
        acc = lambda d: round(d["correct"] / d["total"], 4) if d["total"] else None
        wsum, wpass, wcount = 0.0, 0, 0
        wmap_score = {}
        for r in rows:
            wid = r[9]
            if wid is None:
                continue
            meta = {}
            try: meta = json.loads(r[13] or "{}")
            except Exception: pass
            wt = float(meta.get("weight", 1.0) or 1.0)
            rec = wmap_score.setdefault(int(wid), {"got": 0.0, "tot": 0.0, "all": True})
            rec["tot"] += wt
            if r[10] == 1:
                rec["got"] += wt
            else:
                rec["all"] = False
        for wid, rec in wmap_score.items():
            wcount += 1
            sw = (rec["got"] / rec["tot"]) if rec["tot"] else 0.0
            wsum += sw
            if rec["all"]:
                wpass += 1
        score_pct = round((wsum / wcount * 100.0), 2) if wcount else 0.0
        return {
            "week_start": week_start, "week_end": week_end,
            "format_version": 3,
            "empty": empty, "total_questions": total, "correct": correct,
            "incorrect": incorrect, "timed_out": timeout,
            "score": correct, "score_pct": score_pct,
            "words_total": wcount, "words_correct": wpass,
            "accuracy": round(correct / total, 4) if total else None,
            "sections": sections,
            "accuracy_vocab": acc(sections["vocab"]),
            "accuracy_en_to_zh": acc(sections["en_to_zh"]),
            "accuracy_zh_to_en": acc(sections["zh_to_en"]),
            "spelling_mistakes": spelling_mistakes,
            "meaning_confusion": meaning_confusion,
            "weak_vocabulary": weak_unique,
            "weak_vocabulary_total": len(weak_unique),
            "recommended_revision": [w["word"] for w in weak_unique[:10]],
        }

    def submit(self, assessment_id: int) -> dict:
        with self._lock:
            a = self.db._query(
                "SELECT id, week_start, week_end, status FROM weekly_assessments WHERE id=?",
                (assessment_id,))
            if not a:
                raise ValueError("测评不存在")
            aid, ws, we, status = a[0]
            if status == "completed":
                return self.state(aid)
            self._expire_and_activate(aid)
            rows = self._qrows(aid)
            if any(not r[6] for r in rows):
                raise ValueError("还有题目未完成，不能提交")
            report = self._build_report(rows, ws, we)
            self._apply_remediation(rows, ws)
            now_iso = self.now().isoformat(timespec="seconds")
            self.db._execute(
                "UPDATE weekly_assessments SET status='completed', submitted_at=?,"
                " score=?, report_json=? WHERE id=?",
                (now_iso, report["score"], json.dumps(report, ensure_ascii=False), aid))
            self.db._commit()
            return self.state(aid)

    def _apply_remediation(self, rows: list, week_start: str) -> None:
        """提交后更新错词补救状态：全对=pass；错/超时=fail；连续 2 次 pass 清除。"""
        by_word = {}
        for r in rows:
            wid = r[9]
            if wid is None:
                continue
            by_word.setdefault(int(wid), []).append(r)
        for wid, items in by_word.items():
            failed = any(r[10] != 1 for r in items)
            # D-07：同一 (word, week) 只结算一次，重复提交/重试不重复累加
            seen = self.db._query(
                "SELECT 1 FROM weekly_remediation_applied WHERE user_key=? AND word_id=? AND week_start=?",
                (self.user_key, wid, week_start))
            if seen:
                continue
            self.db._execute(
                "INSERT OR IGNORE INTO weekly_remediation_applied(user_key, word_id, week_start, outcome)"
                " VALUES(?,?,?,?)",
                (self.user_key, wid, week_start, "fail" if failed else "pass"))
            row = self.db._query(
                "SELECT state, fail_count, consecutive_passes, first_failed_week, last_failed_week,"
                " last_failed_direction FROM weekly_remediation WHERE user_key=? AND word_id=?",
                (self.user_key, wid))
            if failed:
                dirs = [r[3] for r in items if r[10] != 1]
                if row and row[0][4] == week_start:
                    continue
                if row:
                    self.db._execute(
                        "UPDATE weekly_remediation SET state='open', last_failed_week=?,"
                        " fail_count=fail_count+1, consecutive_passes=0, last_failed_direction=?,"
                        " cleared_week='' WHERE user_key=? AND word_id=?",
                        (week_start, dirs[0] if dirs else "", self.user_key, wid))
                else:
                    self.db._execute(
                        "INSERT INTO weekly_remediation(user_key, word_id, state, first_failed_week,"
                        " last_failed_week, fail_count, last_failed_direction) VALUES(?,?,?,?,?,?,?)",
                        (self.user_key, wid, "open", week_start, week_start, 1, dirs[0] if dirs else ""))
            elif row and row[0][0] == "open":
                # 幂等：同一周已结算过不再重复累加
                row2 = self.db._query(
                    "SELECT consecutive_passes, cleared_week FROM weekly_remediation"
                    " WHERE user_key=? AND word_id=?", (self.user_key, wid))
                if row2 and row2[0][1] == week_start:
                    continue
                passes = int(row[0][2] or 0) + 1
                if passes >= 2:
                    self.db._execute(
                        "UPDATE weekly_remediation SET state='cleared', consecutive_passes=?,"
                        " cleared_week=?, last_failed_week=? WHERE user_key=? AND word_id=?",
                        (passes, week_start, week_start, self.user_key, wid))
                else:
                    self.db._execute(
                        "UPDATE weekly_remediation SET consecutive_passes=? WHERE user_key=? AND word_id=?",
                        (passes, self.user_key, wid))
        self.db._commit()

    def history(self, limit: int = 20) -> list[dict]:
        rows = self.db._query(
            "SELECT id, week_start, week_end, status, submitted_at, total_questions, score,"
            " report_json FROM weekly_assessments WHERE user_key=? AND status='completed'"
            " ORDER BY week_start DESC LIMIT ?", (self.user_key, max(1, min(100, limit))))
        out = []
        for aid, ws, we, status, sub, total, score, rj in rows:
            rep = json.loads(rj) if rj else None
            if rep:
                rep = self._with_full_weak(rep, self._qrows(aid))
            out.append({"week_start": ws, "week_end": we, "status": status,
                        "submitted_at": sub, "total_questions": total, "score": score,
                        "report": rep})
        return out
