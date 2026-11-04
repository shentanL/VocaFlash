# -*- coding: utf-8 -*-
"""学习会话服务：编排会话、驱动 SM-2、心流调节、打卡统计。

设计（ADHD 对症）:
- 复习优先：到期旧词永远排在新词前
- 短会话：配额由 scheduler 控制（15 卡封顶 / 3 卡微学习）
- 心流跨会话记忆：连续答对 3 → 下次新词+2；连续答错 2 → 降量+建议休息
- 即时反馈：每次答题返回 streak / 对错 / 下一张卡
"""
import datetime
import re
from urllib.parse import quote
from typing import Callable, Optional

from .srs import review as srs_review
from .phonetics import word_phonemes
from .word_affix import analyze as affix_analyze, related_words as affix_related
from .memory_tools import homophone as mem_homophone, confusable as mem_confusable
from .word_forms import lookup as forms_lookup
from .word_examples import examples_for
from .sentence_roles import roles_for, attach
from .countability import countability
from .plurals import plural
from .multiclass import multiclass
from .palace import stubborn_words, BEDTIME_MAX, MORNING_MAX, bedtime_words_for
from .scheduler import (
    COOLDOWN_NEW_WORDS,
    MISTAKES_FOR_COOLDOWN,
    STREAK_FOR_BOOST,
    FlowState,
    SessionType,
    build_session_plan,
)

MASTERED_INTERVAL_DAYS = 21  # 间隔 >= 21 天视为长期记忆


# 闯关地图每关词数（与前端 CAMP_LEVELS.words 一致）
# 词源 = 浙江专升本「核心词汇」（zhuanshengben core 层，1499 词），
#       全部关卡（含已打过的）统一从该核心词池按 长度 由易到难分段取词。
CAMP_COUNTS = [5, 5, 6, 6, 6, 7, 7, 7, 8, 8, 8, 9]


class StudyService:
    def __init__(self, db, today_fn: Optional[Callable[[], datetime.date]] = None):
        self.db = db
        self.today_fn = today_fn or (lambda: datetime.date.today())

    def _today(self) -> str:
        return self.today_fn().isoformat()

    def _flow_state(self) -> FlowState:
        # 基于最近一次会话结尾的连续对/错（跨词心流），COOLDOWN 优先
        max_correct, max_wrong = self.db.last_session_flow()
        if max_wrong >= MISTAKES_FOR_COOLDOWN:
            return FlowState.COOLDOWN
        if max_correct >= STREAK_FOR_BOOST:
            return FlowState.BOOST
        return FlowState.NORMAL

    # ---------- 会话 ----------

    # 智能分层档位：0 起步(3:2:0) → 1 进阶(2:2:1) → 2 攻坚(1:3:1) → 3 冲刺(0:3:2)
    TIER_RATIO = {0: (3, 2, 0), 1: (2, 2, 1), 2: (1, 3, 1), 3: (0, 3, 2)}

    # 拼写训练（生词本）智能选取参数
    SPELL_BASE = 20          # 默认每组卡数
    SPELL_BOOST_EXTRA = 2    # 心流好 → 多给 2 张趁热打铁
    SPELL_COOLDOWN_CAP = 14  # 连错 → 减量休息

    @staticmethod
    def _split_targets(limit: int, level: int) -> tuple[int, int, int]:
        """按档位把 limit 个新词拆成 (基础, 核心, 提高)。"""
        b, c, a = StudyService.TIER_RATIO[max(0, min(3, level))]
        total = b + c + a
        if total <= 0:
            return (0, 0, limit)
        bb = round(limit * b / total)
        cc = round(limit * c / total)
        return (bb, cc, limit - bb - cc)

    def _mastery_level(self, deck_id: int, flow: FlowState) -> int:
        """按 学习进度 + 掌握率 + 近7天正确率 定难度档位(0~3)，心流再上下微调。

        学渣起步 = 0（3 基础 : 2 核心）；越学越好 → 档位越高 → 核心/提高占比越大；
        连续答对(BOOST)+1 档，连续答错(COOLDOWN)-1 档，永远"由易到难"。
        """
        prog = self.db.deck_progress(deck_id)
        progress = prog["learned"] / max(1, prog["total"])
        mastery = prog["mastered"] / max(1, prog["learned"])
        days = self.db.recent_days(7)
        acc = 0.5
        if days:
            c = sum(d.get("correct", 0) for d in days)
            w = sum(d.get("wrong", 0) for d in days)
            if c + w > 0:
                acc = c / (c + w)
        score = 0.5 * progress + 0.3 * mastery + 0.2 * acc
        level = 0 if score < 0.25 else 1 if score < 0.5 else 2 if score < 0.75 else 3
        if flow == FlowState.BOOST:
            level = min(3, level + 1)
        elif flow == FlowState.COOLDOWN:
            level = max(0, level - 1)
        return level

    def _new_words_tiered(self, deck_id: int, limit: int,
                          flow: FlowState = FlowState.NORMAL) -> list:
        """标准学习新词：智能分层取词（默认起步 = 3 基础 + 2 核心）。

        随学习进度/掌握率/近7天正确率提升自动向核心、提高倾斜；心流好+1 档、
        连错降量-1 档。层内按真题频率 + 长度由易到难；某层词不够时自动用
        下一层补齐，保证总数刚好 = limit，永远"先易后难"。
        """
        from ..vocab_features import tier_of as _tier_of
        level = self._mastery_level(deck_id, flow)
        basic_target, core_target, adv_target = self._split_targets(limit, level)
        pool = [w for w in self.db.new_word_pool(deck_id)
                if len(w["word"]) >= 3 and w["word"].isalpha() and not w["word"].isupper()]
        by_tier: dict[str, list] = {"basic": [], "core": [], "advanced": []}
        for w in pool:
            t = _tier_of(w["word"])
            by_tier.setdefault(t, by_tier["core"]).append(w)  # 未知层按 core 处理
        for t in by_tier:
            by_tier[t].sort(key=lambda w: (-int(w.get("exam_freq") or 0),
                                           len(w["word"]), w["word"]))
        picked = (by_tier["basic"][:basic_target]
                  + by_tier["core"][:core_target]
                  + by_tier["advanced"][:adv_target])
        # 某层词不足时按 基础→核心→提高 补齐，保证刚好 limit 个
        if len(picked) < limit:
            seen = {w["id"] for w in picked}
            for t in ("basic", "core", "advanced"):
                for w in by_tier[t]:
                    if w["id"] not in seen and len(picked) < limit:
                        picked.append(w)
                        seen.add(w["id"])
        return picked

    def _difficulty_sorted_words(self, deck_id: int) -> list:
        """把所选词库的词按难度排序（长度优先，分层其次）——学渣由易到难。
        不依赖某个固定词库，中考/专升本/四级都适用。"""
        from ..vocab_features import tier_of as _tier_of
        _TIER = {"basic": 0, "core": 1, "advanced": 2}
        words = [w for w in self.db.all_words(deck_id)
                 if len(w["word"]) >= 3 and w["word"].isalpha() and not w["word"].isupper()]
        words.sort(key=lambda w: (len(w["word"]), _TIER.get(_tier_of(w["word"]), 1), w["word"]))
        return words

    def _core_campaign_words(self, deck_id: int) -> list:
        """热血打字词库 = 浙江专升本「核心词汇」：只取 core 层，按长度由易到难。"""
        from ..vocab_features import tier_of as _tier_of
        words = [w for w in self.db.all_words(deck_id)
                 if len(w["word"]) >= 3 and w["word"].isalpha() and not w["word"].isupper()
                 and _tier_of(w["word"]) == "core"]
        words.sort(key=lambda w: (len(w["word"]), w["word"]))
        return words

    def _spell_diff(self, w: dict) -> float:
        """拼写难度分：分层权重 + 长度（越大越难）。"""
        from ..vocab_features import tier_of as _tier_of
        _TIER = {"basic": 0, "core": 1, "advanced": 2}
        t = _TIER.get(_tier_of(w["word"]), 1)
        return t * 100 + len(w["word"]) * 4

    def _spell_priority(self, w: dict, today: datetime.date) -> float:
        """选取优先级：复习价值（到期/易忘/低稳定性/低频见过）− 近期练习惩罚。"""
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
        """拼写训练：词源 = 生词本，选取/排序全智能。

        选取：到期/易忘/低稳定性/高频优先，刚练过的降权；心流好(BOOST)多给几张，
             连错(COOLDOWN)减量且偏向简单词。
        排序：热身短词起步 → 由易到难，高危易忘词小幅前移。
        """
        if session_type != SessionType.SPELLING:
            raise ValueError("生词本仅支持拼写训练")
        pool = [w for w in self.db.collected_spell_words()
                if w["word"].isalpha() and not w["word"].isupper()]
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
        }

    def start_session(self, deck_key: str, session_type: SessionType,
                      campaign_level: int | None = None,
                      endless_wave: int | None = None,
                      new_words: int | None = None) -> dict:
        if deck_key == "collected":
            return self._start_collected_spelling(session_type)
        deck_id = self.db._deck_id(deck_key)
        if session_type == SessionType.BEDTIME:
            return self.start_bedtime_session(deck_key)
        if session_type == SessionType.MORNING:
            return self.start_morning_session(deck_key)
        deck_id = self.db._deck_id(deck_key)
        if deck_id is None:
            raise ValueError(f"未知词库: {deck_key}")

        flow = self._flow_state()
        today = self._today()
        if campaign_level is not None or endless_wave is not None:
            # 热血打字：词库固定为浙江专升本「核心词汇」，全部关卡统一取核心词
            deck_id = self.db._deck_id("zhuanshengben") or deck_id
            sorted_words = self._core_campaign_words(deck_id)
            if campaign_level is not None:
                if not 1 <= campaign_level <= len(CAMP_COUNTS):
                    raise ValueError(f"未知关卡: {campaign_level}")
                # 按难度比例取段：第1关取最易，最后一关取最难（逐关变难明显）
                total = len(sorted_words)
                count = CAMP_COUNTS[campaign_level - 1]
                start = int((campaign_level - 1) / len(CAMP_COUNTS) * max(0, total - count))
                offset = start
            else:
                wave = max(0, int(endless_wave or 0))
                count = min(5 + wave, 12)
                offset = sum(min(5 + i, 12) for i in range(wave))
            selected = sorted_words[offset:offset + count]
            learned_ids = {w["id"] for w in selected if self.db.get_review_state(w["id"]) is not None}
            review_cards = []
            new_cards = selected
            new_ids = {w["id"] for w in selected} - learned_ids
            plan = {"new_words": len(new_ids), "review_words": len(learned_ids),
                    "total_cards": len(selected), "suggest_break": False}
            flow = FlowState.NORMAL
        else:
            # COUNT 查询替代拉 1000 行再 len()
            due_avail = self.db.due_count(deck_id, today)
            new_avail = self.db.new_word_count(deck_id)
            # 学习等级递进(2026-09): 专升本固定 15/15, 其它按累计学词量递进
            from .level import deck_quota, learned_count, level_info
            _learned = learned_count(self.db)
            _nd, _rd = deck_quota(deck_key, _learned)
            _li = level_info(_learned)
            plan = build_session_plan(session_type, due_avail, new_avail, flow,
                                      new_target=_nd, review_cap=_rd)
            plan["level"] = _li.level
            plan["new_daily"] = _nd
            plan["review_daily"] = _rd
            if session_type == SessionType.NORMAL:
                # 复习量达标(review_daily): 到期不足从已学未到期词补足(2026-09 用户要求 70:30 达标)
                plan["review_words"] = _rd
                plan["total_cards"] = plan["new_words"] + _rd
            # P2-2 冲刺模式: 用户指定新词量(量渐进, 复习量同步涨但永不超过到期量)
            if new_words is not None and new_avail > 0:
                n = max(1, min(int(new_words), new_avail))
                plan["new_words"] = n
                plan["review_words"] = min(due_avail, max(plan["review_words"], n * 2 + 3))
                plan["total_cards"] = plan["new_words"] + plan["review_words"]
                plan["suggest_break"] = False
            # 取卡：复习优先（按到期日），新词按 基础→核心→提高 + 长度 由易到难
            review_cards = self.db.due_words(deck_id, today, plan["review_words"])
            if session_type == SessionType.SPELLING:
                # 拼写训练只练"出现过的词"（学过的）——绝不引入新词（2026-09 用户要求）；
                # 拼写是主动回忆，练远期词同样有价值 → 不限制到期窗口
                new_cards = []
                if len(review_cards) < plan["review_words"]:
                    _have = {c["id"] for c in review_cards}
                    review_cards += self.db.learned_words(
                        deck_id, plan["review_words"] - len(review_cards), _have,
                        today=today)
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]
            else:
                # 标准学习：到期不足时只补「未来 7 天内会到期」的词，
                # 不再从两个月后的词里硬凑复习量（2026-10 效率优化）
                if len(review_cards) < plan["review_words"]:
                    _have = {c["id"] for c in review_cards}
                    review_cards += self.db.learned_words(
                        deck_id, plan["review_words"] - len(review_cards), _have,
                        today=today, within_days=7)
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]
                new_cards = self._new_words_tiered(deck_id, plan["new_words"], flow)

        sid = self.db.create_session(deck_id, session_type.value,
                                     plan["new_words"], plan["review_words"],
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        # O(1) 判断：新词 id 集合（闯关分支已在上面算好，普通分支这里算）
        if campaign_level is None:
            new_ids = {c["id"] for c in new_cards}
            # 把本轮实际取到的新词构成暴露给前端（智能分层展示用）
            from ..vocab_features import tier_of as _tier_of
            _tc: dict[str, int] = {}
            for _c in new_cards:
                _t = _tier_of(_c["word"])
                _tc[_t] = _tc.get(_t, 0) + 1
            plan["new_tiers"] = {"basic": _tc.get("basic", 0),
                                 "core": _tc.get("core", 0),
                                 "advanced": _tc.get("advanced", 0)}
        cards = []
        combined = self._image_first(review_cards + new_cards)
        for pos, c in enumerate(combined):
            cards.append((c["id"], 1 if c["id"] in new_ids else 0, pos))
        self.db.add_session_cards(sid, cards)

        # 直接复用已取数据组装卡列表，省掉一次 list_session_cards 全量查询
        is_spell = session_type == SessionType.SPELLING
        card_list = [self._card_item(c, is_spell, new_ids) for c in combined]

        return {
            "session_id": sid,
            "deck_key": deck_key,
            "session_type": session_type.value,
            "plan": plan,
            "flow_state": flow.value,
            "cards": card_list,
            "card_count": len(card_list),
        }


    def start_bedtime_session(self, deck_key: str) -> dict:
        """睡前 10 分钟：顽固词优先；无顽固 → 回退清今天到期未复习的词(不学新词)。数量可变。"""
        deck_id = self.db._deck_id(deck_key or "zhuanshengben")
        if deck_id is None:
            raise ValueError("词库不存在")
        today = self._today()
        words, kind = bedtime_words_for(self.db, today,
                                        deck_key=deck_key or "zhuanshengben",
                                        limit=BEDTIME_MAX)
        if not words:
            raise ValueError("今天该复习的都清完了 🎉 睡个好觉，明天见")
        sid = self.db.create_session(deck_id, SessionType.BEDTIME.value,
                                     0, len(words),
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        self.db.add_session_cards(sid, [(w["id"], 0, pos)
                                        for pos, w in enumerate(words)])
        card_list = [self._card_item(w, False, set()) for w in words]
        for it in card_list:
            it["is_new"] = False            # 睡前也是先回忆
        return {
            "session_id": sid,
            "deck_key": deck_key,
            "session_type": SessionType.BEDTIME.value,
            "plan": {"new_words": 0, "review_words": len(card_list),
                     "total_cards": len(card_list), "suggest_break": False},
            "flow_state": "normal",
            "cards": card_list,
            "card_count": len(card_list),
            "bedtime": True,
        }

    def start_morning_session(self, deck_key: str) -> dict:
        """次日晨复盘：睡前顽固词快速过一遍（睡眠整合后第一次提取）。数量可变(≤MORNING_MAX)。"""
        deck_id = self.db._deck_id(deck_key or "zhuanshengben")
        if deck_id is None:
            raise ValueError("词库不存在")
        today = self._today()
        words = stubborn_words(self.db, today, deck_key=deck_key or "zhuanshengben",
                               limit=MORNING_MAX)
        if not words:
            raise ValueError("今天没有需要复盘的词 🎉")
        sid = self.db.create_session(deck_id, SessionType.MORNING.value,
                                     0, len(words),
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        self.db.add_session_cards(sid, [(w["id"], 0, pos)
                                        for pos, w in enumerate(words)])
        card_list = [self._card_item(w, False, set()) for w in words]
        for it in card_list:
            it["is_new"] = False            # 晨复盘也是先回忆
        return {
            "session_id": sid,
            "deck_key": deck_key,
            "session_type": SessionType.MORNING.value,
            "plan": {"new_words": 0, "review_words": len(card_list),
                     "total_cards": len(card_list), "suggest_break": False},
            "flow_state": "normal",
            "cards": card_list,
            "card_count": len(card_list),
            "morning": True,
        }

    def _image_first(self, cards: list) -> list:
        """把有配图的词排到前面。

        用户要求「打开卡片正面就能看到图」，所以出题顺序要让有图的先上。
        sorted 是稳定排序，同一组内仍保持原有的难度/语法顺序。
        """
        if not cards:
            return cards
        wid = lambda c: c.get("id") or c.get("word_id")
        ids = [wid(c) for c in cards]
        qm = ",".join("?" * len(ids))
        try:
            rows = self.db._query(
                "SELECT id FROM words WHERE id IN (%s) AND "
                "(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))" % qm, tuple(ids))
            has = {r[0] for r in rows}
        except Exception:
            return cards
        return sorted(cards, key=lambda c: 0 if wid(c) in has else 1)

    def _card_item(self, c: dict, is_spell: bool, new_ids: set) -> dict:
        """单张卡组装（start_session / resume_session 共用）。"""
        wid = c.get("id") or c.get("word_id")
        item = {
            "word_id": wid, "word": ("" if is_spell else c["word"]),
            "phonetic": c["phonetic"],
            "meaning": c["meaning"], "example": c["example"], "example_cn": c["example_cn"],
            "example_video": c.get("example_video"),
            "example_roles": roles_for(c["example"]),       # 句子成分色(2026-09)
            "countability": countability(c["word"]),           # 名词可数性(2026-09)
            "plural": plural(c["word"]),
            "multiclass": multiclass(c["word"]),
            "mnemonic": c.get("mnemonic", ""),
            "is_new": wid in new_ids,
            "phonemes": word_phonemes(c["phonetic"]),
            "examples": attach(examples_for(c["word"], c["example"], c["example_cn"])),
        }
        if c.get("example_video"):
            from .. import vocab_features as _vf
            item = _vf.clean_example(item)
        # 配图(2026-11): 启用「严格审核通过」+「宽松复核救回」两类。
        # 放在 is_spell 判断之外，拼写模式也要用图当回忆线索。
        try:
            _img = self.db._query(
                "SELECT image_url, image_thumb FROM words WHERE id=? AND "
                "(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))", (wid,))
            if _img and _img[0][0]:
                item["image_url"] = _img[0][0]
                item["image_thumb"] = _img[0][1] or _img[0][0]
        except Exception:
            pass
        if not is_spell and c["word"]:
            item["affix"] = affix_analyze(c["word"])
            item["related"] = affix_related(c["word"])
            item["homophone"] = mem_homophone(c["word"])
            item["confusable"] = mem_confusable(c["word"])
            item["word_forms"] = forms_lookup(c["word"])
            from .word_collocations import get as coll_get  # 常考搭配(2026-09)
            item["collocations"] = coll_get(c["word"])[:6]
        if is_spell and c["word"]:
            item["audio_url"] = "/api/speech/audio?word=" + quote(c["word"]) + "&voice=en-US-JennyNeural&rate=%2B0%25"
            item["word_secret"] = c["word"]
        return item

    def resume_session(self, session_id: int) -> dict:
        """中途退出续学：返回会话剩余卡，接上次继续。"""
        session = self.db.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.get("ended_at"):
            raise ValueError("这个会话已经结束，开个新的吧")
        deck_key = self.db._deck_key(session["deck_id"])
        if deck_key is None:
            raise ValueError("词库不存在")
        remaining = self.db.session_remaining_cards(session_id)
        if not remaining:
            raise ValueError("没有剩余卡，开个新会话吧")
        # 有配图的词排前面，保证卡片正面一打开就有图
        remaining = self._image_first([dict(r) for r in remaining])
        is_spell = session["session_type"] == SessionType.SPELLING.value
        new_ids = {r["word_id"] for r in remaining if r["is_new"]}
        card_list = [self._card_item(r, is_spell, new_ids) for r in remaining]
        # 全部原始卡（供背诵默写用）：续学后默写不能只剩没背完的词
        all_rows = self.db.list_session_cards(session_id)
        all_new = {r["word_id"] for r in all_rows if r["is_new"]}
        all_cards = [self._card_item(r, is_spell, all_new) for r in all_rows]
        return {
            "session_id": session_id,
            "deck_key": deck_key,
            "session_type": session["session_type"],
            "plan": {"new_words": 0, "review_words": 0,
                     "total_cards": len(card_list), "suggest_break": False,
                     "due_remaining": 0},
            "flow_state": "normal",
            "cards": card_list,
            "all_cards": all_cards,
            "card_count": len(card_list),
            "resumed": True,
        }

    _TYPE_LABEL = {
        "normal": "标准学习",
        "micro": "闪电微学习",
        "spelling": "拼写训练",
        "bedtime": "睡前顽固词",
        "morning": "晨复盘",
    }

    def pending_session(self, deck_key: str) -> dict | None:
        """读取该词库最近未完成会话（入口显示「继续上次」+ 会话类型标签）。"""
        deck_id = self.db._deck_id(deck_key)
        if deck_id is None:
            return None
        sid = self.db.unfinished_session(deck_id)
        if sid is None:
            return None
        remaining = self.db.session_remaining_cards(sid)
        if not remaining:
            return None
        session = self.db.get_session(sid) or {}
        stype = session.get("session_type") or "normal"
        return {"session_id": sid, "remaining": len(remaining),
                "session_type": stype,
                "label": self._TYPE_LABEL.get(stype, "学习")}

    def start_weak_session(self, word_ids: list[int]) -> dict:
        """?????????????????????????????????????"""
        ids = [int(x) for x in (word_ids or []) if x]
        if not ids:
            raise ValueError("????????")
        words = self.db.words_by_ids(ids)
        if not words:
            raise ValueError("?????")
        deck_id = words[0]["deck_id"]
        sid = self.db.create_session(deck_id, "normal", 0, len(words),
                                     self.today_fn().isoformat() + " " +
                                     datetime.datetime.now().strftime("%H:%M:%S"))
        self.db.add_session_cards(sid, [(w["id"], 0, pos) for pos, w in enumerate(words)])
        card_list = []
        for c in words:
            item = {
                "word_id": c["id"], "word": c["word"], "phonetic": c["phonetic"],
                "meaning": c["meaning"], "example": c["example"], "example_cn": c["example_cn"],
                "example_video": c.get("example_video"),
                "example_roles": roles_for(c["example"]),
                "countability": countability(c["word"]),
                "plural": plural(c["word"]),
                "multiclass": multiclass(c["word"]),
                "mnemonic": c.get("mnemonic", ""),
                "is_new": False,
                "phonemes": word_phonemes(c["phonetic"]),
                "examples": attach(examples_for(c["word"], c["example"], c["example_cn"])),
            }
            item["affix"] = affix_analyze(c["word"])
            item["related"] = affix_related(c["word"])
            item["homophone"] = mem_homophone(c["word"])
            item["confusable"] = mem_confusable(c["word"])
            item["word_forms"] = forms_lookup(c["word"])
            card_list.append(item)
        return {
            "session_id": sid,
            "deck_key": "weak",
            "session_type": "normal",
            "plan": {"new_words": 0, "review_words": len(words), "suggest_break": False},
            "flow_state": "normal",
            "cards": card_list,
            "card_count": len(card_list),
            "weak_retry": True,
        }

    def answer(self, session_id: int, word_id: int, quality: int,
               response_time_ms: int = 0, spelling: str = "") -> dict:
        """处理一次答题：SM-2 落库 + 即时反馈 + 下一张卡。

        热路径优化：写操作合并为单事务（3 次 commit → 1 次），
        stats/streak/去重集合由一次 session_answers_detail 在内存计算（3 次查询 → 1 次）。
        """
        session = self.db.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.get("ended_at"):
            raise ValueError("这个会话已经结束，开个新的吧")

        # 防重复答题 + 累计统计（一次查询取全部答题记录，内存计算）
        answers = self.db.session_answers_detail(session_id)
        answered = {a[1] for a in answers}
        if word_id in answered and not self.db.card_in_retry(session_id, word_id):
            raise ValueError(f"单词 {word_id} 已在本会话作答过")

        rs = self.db.get_review_state(word_id)

        # 拼写训练：以拼写是否正确覆盖 quality（拼对=5 认识，拼错=1 不认识）
        if session["session_type"] == SessionType.SPELLING.value:
            real = (self.db.get_word_by_id(word_id) or {}).get("word", "")
            # 判定放宽：连字符/撇号不算错（e-mail=email、o'clock=oclock、hard-working=hardworking）
            typed = re.sub(r"[^a-z]", "", (spelling or "").lower())
            correct = bool(real) and typed == re.sub(r"[^a-z]", "", real.lower())
            quality = 5 if correct else 1

        # FSRS 间隔重复：按 稳定性+难度+上次复习时间 计算下次到期日
        result = srs_review(rs, quality, self.today_fn())
        due_date = result["due_date"]

        # 顽固词(早晚清顽固词)清完后从"需要复习"扣掉: 当天已练过, 答错也推到明天, 避免标准复习重复出现
        if session["session_type"] in (SessionType.BEDTIME.value, SessionType.MORNING.value):
            _today_iso = self.today_fn().isoformat()
            if due_date <= _today_iso:
                due_date = (self.today_fn() + datetime.timedelta(days=1)).isoformat()

        correct = quality >= 3
        in_retry = self.db.card_in_retry(session_id, word_id)
        if in_retry:
            # 重学卡已答（对错都消费）——重学再错 = 真遗忘，继续往下走，避免同一个词无限循环
            self.db.consume_retry(session_id, word_id)
        elif not correct:
            # 首次答错：排到本轮尾部再学一次
            self.db.requeue_card(session_id, word_id)
        consec_correct = (rs["consecutive_correct"] if rs else 0) + (1 if correct else 0)
        consec_wrong = (rs["consecutive_wrong"] if rs else 0) + (0 if correct else 1)
        if not correct:
            consec_correct = 0
        else:
            consec_wrong = 0
        mastered = 1 if result["interval_days"] >= MASTERED_INTERVAL_DAYS else 0

        try:
            self.db.upsert_review_state(
                word_id, result["reps"], result["interval_days"], result["difficulty"],
                due_date, consec_correct, consec_wrong, mastered, commit=False,
                stability=result["stability"], difficulty=result["difficulty"],
                fsrs_state=result["fsrs_state"], fsrs_step=result["fsrs_step"],
                last_review=result["last_review"], reps=result["reps"], lapses=result["lapses"],
            )

            is_new = self.db.card_is_new(session_id, word_id)
            if in_retry:
                # 重学卡：更新为最终结果，不再新增记录（同一词只算一次）
                self.db.update_answer(session_id, word_id, quality, response_time_ms,
                                      commit=False)
            else:
                self.db.add_answer(session_id, word_id, quality, response_time_ms, is_new,
                                   commit=False)

            # 统计在内存计算（原 session_answer_stats + current_session_streak 两次查询）
            # 一个词只算一条：重学卡用最终结果替换旧记录，避免重复计数
            base = [(a[0], a[1], a[2], a[3]) for a in answers if a[1] != word_id]
            base.append((None, word_id, quality, 1 if is_new else 0))
            total = len(base)
            stats_correct = sum(1 for a in base if a[2] >= 3)
            stats_wrong = total - stats_correct
            new_answered = sum(1 for a in base if a[3])

            # 连续答对：从旧记录尾部数起，再接本次
            streak = 0
            for a in reversed(answers):
                if a[2] >= 3:
                    streak += 1
                else:
                    break
            streak = streak + 1 if correct else 0
            best = max(session["streak_best"] or 0, streak)
            self.db.update_session_answered(session_id, stats_correct, stats_wrong, best,
                                            commit=False)

            total_cards = self.db.session_card_count(session_id)
            next_card = self.db.next_unanswered_card(session_id)
            self.db._commit()  # 一次落盘
        except Exception:
            self.db._rollback()
            raise

        done = next_card is None
        if next_card is not None:
            # 把下一张卡（含重学卡）补全成前端可直接渲染的完整卡片，服务端作为顺序权威
            is_spell = session["session_type"] == SessionType.SPELLING.value
            _nids = {next_card["word_id"]} if next_card.get("is_new") else set()
            next_card = self._card_item(next_card, is_spell, _nids)

        # 打错/不认识/模糊（quality<5，即 1 或 3）→ 自动加入生词库
        collected = False
        if quality < 5:
            try:
                _src = "拼写训练自动收录" if session["session_type"] == SessionType.SPELLING.value else "背单词自动收录"
                _r = self.db.collect_word_by_id(word_id, source=_src)
                collected = bool(_r.get("collected"))
            except Exception:
                collected = False

        res = {
            "correct": correct,
            "quality": quality,
            "collected": collected,
            "streak": streak,
            "streak_best": best,
            "session_done": done,
            "next_card": next_card,
            "answered": total,
            "total_cards": total_cards,
        }
        # 拼写训练：返回正确单词供前端展示
        if session["session_type"] == SessionType.SPELLING.value:
            w = self.db.get_word_by_id(word_id)
            res["word"] = (w or {}).get("word", "")
            res["meaning"] = (w or {}).get("meaning", "")
        return res

    def _next_card(self, session_id: int) -> Optional[dict]:
        card = self.db.next_unanswered_card(session_id)
        if card is None:
            return None
        return {
            "word_id": card["word_id"], "word": card["word"], "phonetic": card["phonetic"],
            "meaning": card["meaning"], "example": card["example"],
            "example_cn": card["example_cn"],
            "example_video": card.get("example_video"),
            "example_roles": roles_for(card["example"]),
            "countability": countability(card["word"]),
            "plural": plural(card["word"]),
            "is_new": bool(card["is_new"]),
            "phonemes": word_phonemes(card["phonetic"]),
            "examples": attach(examples_for(card["word"], card["example"], card["example_cn"])),
        }

    def finish_session(self, session_id: int) -> dict:
        """结束会话：写入每日统计，返回奖励画面数据（ADHD 完成激励）。"""
        session = self.db.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        stats = self.db.session_answer_stats(session_id)
        if session.get("ended_at"):
            # 幂等：已结束的会话不再重复累计（防止重复提交把每日统计算两遍）
            seconds = 0
        else:
            ended_at = datetime.datetime.now()
            self.db.end_session(session_id, ended_at.isoformat(timespec="seconds"))
            # 时长（秒）
            try:
                start = datetime.datetime.fromisoformat(session["started_at"])
                seconds = max(0, int((ended_at - start).total_seconds()))
            except ValueError:
                seconds = 0
            self.db.upsert_daily_stats(
                self.today_fn().isoformat(),
                new=stats["new_answered"],
                review=stats["total"] - stats["new_answered"],
                correct=stats["correct"],
                wrong=stats["wrong"],
                seconds=seconds,
            )
        accuracy = round(stats["correct"] / stats["total"], 2) if stats["total"] else 0.0
        streak = self.calc_streak()
        _today = self.db.get_daily_stats(self.today_fn().isoformat()) or {}

        return {
            "session_id": session_id,
            "correct": stats["correct"],
            "wrong": stats["wrong"],
            "total": stats["total"],
            "new_learned": stats["new_answered"],
            "accuracy": accuracy,
            "streak_best": session["streak_best"] or 0,
            "streak_days": streak,
            "duration_s": seconds,
            "today": {
                "new": _today.get("new_count", 0),
                "review": _today.get("review_count", 0),
                "correct": _today.get("correct", 0),
                "wrong": _today.get("wrong", 0),
                "seconds": _today.get("study_seconds", 0),
            },
        }

    # ---------- 统计 ----------

    def calc_streak(self) -> int:
        """连续打卡天数：从今天往回数连续有学习记录的天数。

        优化：一次查询取全部日期集合，内存数连续天数（原实现最坏 366 次单行查询）。
        """
        today = self.today_fn()
        since = (today - datetime.timedelta(days=365)).isoformat()
        dates = self.db.recent_dates(since)
        streak = 0
        for i in range(366):
            if (today - datetime.timedelta(days=i)).isoformat() in dates:
                streak += 1
            else:
                break
        return streak

    def overview(self) -> dict:
        total = sum(d["total_words"] for d in self.db.list_decks())
        learned = self.db.learned_count()
        mastered = self.db.mastered_count()
        day = self.db.get_daily_stats(self._today())
        return {
            "total_words": total,
            "learned_words": learned,
            "mastered_words": mastered,
            "learning_words": max(0, learned - mastered),
            "streak_days": self.calc_streak(),
            "today": day or {"new_count": 0, "review_count": 0, "correct": 0,
                             "wrong": 0, "study_seconds": 0},
            "mastery_levels": {
                "未学习": total - learned,
                "学习中": max(0, learned - mastered),
                "已掌握": mastered,
            },
        }

    def daily_history(self, days: int = 7) -> list[dict]:
        return self.db.recent_days(days)
