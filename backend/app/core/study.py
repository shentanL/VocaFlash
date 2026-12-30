# -*- coding: utf-8 -*-
"""学习会话服务：编排会话、驱动 SM-2、心流调节、打卡统计。

设计（ADHD 对症）:
- 复习优先：到期旧词永远排在新词前
- 短会话：配额由 scheduler 控制（15 卡封顶 / 3 卡微学习）
- 心流跨会话记忆：连续答对 3 → 下次新词+2；连续答错 2 → 降量+建议休息
- 即时反馈：每次答题返回 streak / 对错 / 下一张卡
"""
import datetime

from . import flags
import json
import random
import re
from functools import lru_cache
from urllib.parse import quote
from typing import Callable, Optional

from .srs import review as srs_review, retrievability as srs_retrievability
from .phonetics import word_phonemes
from .word_affix import analyze as affix_analyze, related_words as affix_related
from .memory_tools import (
    confusable as mem_confusable,
    confusable_groups as mem_confusable_groups,
    homophone as mem_homophone,
)
from .synonyms import all_groups as synonym_groups
from .word_forms import lookup as forms_lookup
from .word_examples import examples_for
from .sentence_roles import roles_for, attach
from .countability import countability
from .plurals import plural
from .multiclass import multiclass
from .palace import (stubborn_words, BEDTIME_MAX, MORNING_MAX,
                     bedtime_words_for, bedtime_fallback_words)
from .scheduler import (
    COOLDOWN_NEW_WORDS,
    MISTAKES_FOR_COOLDOWN,
    STREAK_FOR_BOOST,
    FlowState,
    SessionType,
    build_session_plan,
)

MASTERED_INTERVAL_DAYS = 21  # 间隔 >= 21 天视为长期记忆


@lru_cache(maxsize=1)
def _cluster_index() -> dict[str, frozenset]:
    """词 → 语义簇 id 集合（形近词组 + 同义词组）。

    队列排序用：同簇词相邻会产生前摄干扰（Tinkham 1993/1997、Waring 1997、
    Nation 2000/2001：语义聚类学词一致有害）。索引只建一次，进程内复用。
    """
    idx: dict[str, set] = {}
    for prefix, groups in (("c", mem_confusable_groups()), ("s", synonym_groups())):
        for gi, g in enumerate(groups or []):
            words = [str(w).strip().lower() for w in (g.get("words") or []) if str(w).strip()]
            if len(words) < 2:
                continue
            cid = f"{prefix}{gi}"
            for w in words:
                idx.setdefault(w, set()).add(cid)
    return {w: frozenset(v) for w, v in idx.items()}


def _clusters_of(word: str) -> frozenset:
    return _cluster_index().get((word or "").strip().lower(), frozenset())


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

    def _now_str(self) -> str:
        """今天日期 + 当前时刻（统一用注入日期，保证测试可复现）。"""
        return self.today_fn().isoformat() + " " + datetime.datetime.now().strftime("%H:%M:%S")

    def _settle_answers(self, session: dict, seconds: int = 0) -> None:
        """把会话答题统计按归属日写入每日统计（跨午夜/跨天会话记到正确的天）。

        严谨化（2026-12-03）：以 `daily_settlements`（session_id, date）台账为准，
        只把「当前累计 - 已入账」的**增量**写进 daily_stats：
          - 重复结算 → 增量为 0，不会重复累加（曾导致 12-01 多算 13 张）；
          - 会话续学后补答 → 增量补记，不漏；
          - 跨天会话 → 每个日期各记一次。
        """
        start_day = (session.get("started_at") or "")[:10]
        settled_any = False
        for d, total, correct, wrong, new in self.db.session_answer_dates(session["id"]):
            total = int(total or 0)
            if total <= 0:
                continue
            new = int(new or 0)
            review = total - new
            prev = self.db.get_settlement(session["id"], d)
            dn, dr = new - prev["new_count"], review - prev["review_count"]
            dc, dw = int(correct or 0) - prev["correct"], int(wrong or 0) - prev["wrong"]
            if dn or dr or dc or dw:
                # 统计只增不减：若历史记录比当前还大（旧数据异常），不写负数
                self.db.upsert_daily_stats(
                    d, new=max(0, dn), review=max(0, dr),
                    correct=max(0, dc), wrong=max(0, dw),
                    seconds=seconds if d == start_day else 0,
                    source="answers")
                self.db.put_settlement(session["id"], d, new, review,
                                       int(correct or 0), int(wrong or 0))
                settled_any = True
        if settled_any:
            self.db.mark_session_settled(
                session["id"], datetime.datetime.now().isoformat(timespec="seconds"))

    def _settle_and_close(self, session_id: int) -> None:
        """把未完成会话收尾：答题统计写进归属日 + 标记结束（幂等）。"""
        session = self.db.get_session(session_id)
        if session is None or session.get("ended_at"):
            return
        self.db.end_session(session_id, datetime.datetime.now().isoformat(timespec="seconds"))
        self._settle_answers(session, seconds=0)

    def _reset_open_sessions(self, deck_id: int) -> None:
        """开新会话前收尾该词库全部未结束会话。

        两类的根：隔天旧快照（词可能已在别的会话学过）与同日被新会话替换的
        残留会话。统一收尾后 pending 只剩"今天、唯一、进行中"这一条。
        """
        for sid in self.db.open_sessions(deck_id):
            self._settle_and_close(sid)

    def _card_still_pending(self, r: dict, today: str) -> bool:
        """续学逐卡重校验：会话快照可能已过期，只保留「现在仍该学」的卡。

        - 重学队列的卡（答错排尾的）永远保留——它正等着重学；
        - 词仍无复习记录 → 还是新词，保留；
        - 快照标新词但已有复习记录 → 已在别处学过，丢弃（不再重复计新词）；
        - 复习卡但今天已复习过 → 丢弃（同日不重复）。
        """
        if r.get("in_retry"):
            return True
        rs = self.db.get_review_state(r["word_id"])
        if rs is None:
            return True
        if r.get("is_new"):
            return False
        return (rs.get("last_review") or "")[:10] != today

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
        alpha, beta = 2.0, 2.0      # Beta 先验：几道题的波动不会把难度档拉满/打穿
        if days:
            c = sum(d.get("correct", 0) for d in days)
            w = sum(d.get("wrong", 0) for d in days)
            acc = (c + alpha) / (c + w + alpha + beta)
        score = 0.5 * progress + 0.3 * mastery + 0.2 * acc
        level = 0 if score < 0.25 else 1 if score < 0.5 else 2 if score < 0.75 else 3
        # V2.1：COOLDOWN 只通过配额降量（quota.py 单点生效），不再同时降难度档，
        # 避免「减量 + 降难度」双重惩罚；BOOST 仍保留 +1 档（鼓励挑战）。
        if flow == FlowState.BOOST:
            level = min(3, level + 1)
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
        # 准入规则（长度/格式/缩写/连字符）已由 db.new_word_pool 统一过滤，这里不再重复
        pool = self.db.new_word_pool(deck_id)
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
        # 某层词不足 → 按当前档位的优先顺序跨层补齐（V2.1）
        # 起步：基础→核心→提高；进阶：核心→基础→提高；
        # 攻坚：核心→提高→基础；冲刺：提高→核心→基础
        _FILL_ORDER = {0: ("basic", "core", "advanced"),
                       1: ("core", "basic", "advanced"),
                       2: ("core", "advanced", "basic"),
                       3: ("advanced", "core", "basic")}
        if len(picked) < limit:
            seen = {w["id"] for w in picked}
            for t in _FILL_ORDER[level]:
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
        self._reset_open_sessions(0)   # 生词本拼写开新轮前收尾旧会话（防重复卡）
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

    MERGE_ROUND_TWO_DECKS = ("zhongkao", "zhuanshengben")
    MERGE_LABELS = {"zhongkao": "中考池", "zhuanshengben": "专升本核心"}
    # 用户要求「中考池 + 专升本核心」像之前一样合起来：两池覆盖率达到该比例即合并
    # （100% 二轮 → 原逻辑；接近完成时提前合并，剩余新词并入合并会话一起学）。
    MERGE_MIN_COVERAGE = 0.95

    def merged_round_two_info(self) -> dict | None:
        """标准学习合并：中考池 + 专升本核心池进入二轮（或接近完成）时返回合并信息。"""
        if not flags.enabled("round_two_merge", True):
            return None
        deck_ids = {k: self.db._deck_id(k) for k in self.MERGE_ROUND_TWO_DECKS}
        if any(v is None for v in deck_ids.values()):
            return None
        counts: dict[str, dict] = {}
        for k, did in deck_ids.items():
            pool = self.db.pool_count(did)
            covered = self.db.pool_covered_count(did)
            if pool <= 0:
                return None
            if covered < pool and (covered / pool) < self.MERGE_MIN_COVERAGE:
                return None
            counts[k] = {"pool": pool, "covered": covered}
        from .level import learned_count
        from .plans import round_total
        learned = learned_count(self.db)
        targets = {k: round_total(k, learned) for k in self.MERGE_ROUND_TWO_DECKS}
        return {
            "active": True,
            "decks": list(self.MERGE_ROUND_TWO_DECKS),
            "labels": {k: self.MERGE_LABELS[k] for k in self.MERGE_ROUND_TWO_DECKS},
            "targets": targets,
            "target": sum(targets.values()),
            "counts": counts,
        }

    PIN_MAX_PER_SESSION = 3

    def _pin_marks(self, combined: list[dict]) -> tuple[set[int], set[int]]:
        """会话内所有命中 pin 的词（含本来就是补足/到期卡而无需追加的）。"""
        if not flags.enabled("search_pin", True):
            return set(), set()
        try:
            info = self.db.pinned_word_info()
        except Exception:
            return set(), set()
        present = {int(c["id"]) for c in combined if c.get("id") is not None}
        pin_ids = {wid for wid in info if wid in present}
        pin_new = {wid for wid in pin_ids if info[wid].get("new")}
        return pin_ids, pin_new

    def _pin_cards_for_session(self, today: str, existing: list[dict]) -> list[dict]:
        """标准学习 pin 注入：未服务 pending 优先，其次到期 active；去重后最多 3 张。"""
        if not flags.enabled("search_pin", True):
            return []
        ids = {int(c["id"]) for c in existing if c.get("id") is not None}
        words = {(c.get("word") or "").strip().lower() for c in existing if c.get("word")}
        try:
            return self.db.pinned_cards(today, limit=self.PIN_MAX_PER_SESSION,
                                        exclude_ids=ids, exclude_words=words)
        except Exception:
            return []

    def preview_standard_session(self, deck_key: str = "zhuanshengben") -> dict | None:
        """只读预览标准学习本轮真实张数（当前只有二轮合并需要精确预览）。

        不创建会话、不写任何表；取卡算法与 `_start_merged_round_two` 完全一致，
        避免首页显示「本轮 50 张」而实际开局只有回顾/薄弱/加练的几十张。
        """
        if deck_key not in self.MERGE_ROUND_TWO_DECKS:
            return None
        info = self.merged_round_two_info()
        if not info:
            return None
        try:
            r = self._start_merged_round_two(info, SessionType.NORMAL, dry_run=True)
            return {
                "active": True,
                "card_count": int(r["card_count"]),
                "new_count": int(r["new_count"]),
                "review_count": int(r["review_count"]),
                "merge_target": int(info["target"]),
            }
        except Exception:
            return None

    def _start_merged_round_two(self, info: dict, session_type: SessionType,
                                dry_run: bool = False) -> dict:
        """二轮合并标准学习：把中考池与专升本核心池的到期/回访/薄弱复习合为一轮。

        仍遵守二轮 float：到期不足不拿未到期词硬凑；新词恒为 0。
        dry_run=True 时只计算不入库，供首页/学习页展示真实本轮张数。
        """
        today = self._today()
        flow = self._flow_state()
        deck_ids = {k: self.db._deck_id(k) for k in info["decks"]}
        total_target = int(info["target"])
        recall_quota = max(3, int(round(total_target * 0.15))) if total_target >= 10 else 0

        # 到期卡：两库分别取，再按统一风险口径合并（跨库去重靠 word id）。
        due_cards: list[dict] = []
        per_limit = max(0, total_target - recall_quota) + 20
        for key in info["decks"]:
            for c in self.db.due_words(deck_ids[key], today, per_limit):
                c["_deck_key"] = key
                due_cards.append(c)

        # 老词回访槽：两库候选合并，已掌握词仍受 ≤50% 限制。
        recall_cards: list[dict] = []
        if recall_quota:
            cutoff = (self.today_fn() - datetime.timedelta(days=21)).isoformat()
            candidates: list[dict] = []
            for key in info["decks"]:
                for c in self.db.stale_words(deck_ids[key], cutoff, recall_quota * 3):
                    c["_deck_key"] = key
                    candidates.append(c)
            candidates.sort(key=lambda c: (
                self.db._risk_band(c.get("_risk", 1.0)),
                -int(c.get("_freq") or 0),
                c.get("last_review") or "",
            ))
            mastered_cap = max(1, (recall_quota + 1) // 2)
            mastered_taken = 0
            for c in candidates:
                if len(recall_cards) >= recall_quota:
                    break
                if c.get("mastered"):
                    if mastered_taken >= mastered_cap:
                        continue
                    mastered_taken += 1
                recall_cards.append(c)
        _recall_ids = {c["id"] for c in recall_cards}
        due_cards = [c for c in due_cards if c["id"] not in _recall_ids]

        # 昨日强化练习凑数的词今天不再进队列。
        _y = (self.today_fn() - datetime.timedelta(days=1)).isoformat()
        _extra_y = self.db.extra_practice_ids_on(_y)
        if _extra_y:
            due_cards = [c for c in due_cards if c["id"] not in _extra_y]
        due_cards.sort(key=lambda c: (
            self.db._risk_band(c.get("_risk", 1.0)),
            -int(c.get("_freq") or 0),
            -int(c.get("_days") or 0),
            c.get("word") or "",
        ))
        due_cards = due_cards[:max(0, total_target - len(recall_cards))]
        review_cards = recall_cards + due_cards
        _due_ids = {c["id"] for c in due_cards}
        review_ids = {c["id"] for c in review_cards}

        # 薄弱词回灌：最多 2 张，只从合并的两个池里取。
        _weak_ids: set[int] = set()
        extra_weak: list[dict] = []
        merged_dids = set(deck_ids.values())
        if len(review_cards) >= 10:
            cands = self.db.ability_weak("recall", 8) + self.db.ability_weak("meaning", 8)
            for w in cands:
                if len(_weak_ids) >= 2:
                    break
                wid = int(w["word_id"])
                if wid in review_ids:
                    continue
                row = self.db._query(
                    "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
                    " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
                    " COALESCE(r.stability,0), COALESCE(r.last_review,''),"
                    " COALESCE(w.exam_freq,0), w.deck_id"
                    " FROM words w JOIN review_state r ON r.word_id=w.id"
                    " WHERE w.id=? AND COALESCE(r.mastered,0)=0", (wid,))
                if not row:
                    continue
                r = row[0]
                did = int(r[13])
                if did not in merged_dids:
                    continue
                d = self.db._word_dict(r[:8])
                d["due_date"] = r[8]
                d["interval_days"] = r[9]
                d["_freq"] = int(r[12] or 0)
                d["_days"] = 0
                d["_risk"] = 1.0
                d["_deck_key"] = next(k for k, v in deck_ids.items() if v == did)
                _weak_ids.add(wid)
                review_ids.add(wid)
                extra_weak.append(d)

        # 剩余新词（两池合计）：覆盖率达到合并线但尚未 100% 时，把剩余新词也并入同一轮，
        # 避免合并入口把中考/专升本尾部的未学词藏起来。配额与分层规则沿用专升本。
        new_cards: list[dict] = []
        new_ids: set[int] = set()
        _q = None
        _new_pool_avail = sum(self.db.new_word_count(deck_ids[k]) for k in info["decks"])
        if _new_pool_avail > 0:
            from .quota import calculate_session_quota
            from .level import learned_count, level_info
            from ..vocab_features import tier_of as _tier_of
            _learned = learned_count(self.db)
            _li = level_info(_learned)
            _today_new = sum(self.db.new_learned_today(deck_ids[k], today)
                             for k in info["decks"])
            _q = calculate_session_quota(
                "zhuanshengben", SessionType.NORMAL,
                today_new_count=_today_new,
                new_pool_remaining=_new_pool_avail,
                due_pool_remaining=len(due_cards) + len(recall_cards),
                flow=flow, learned=_learned)
            _new_quota = max(0, min(int(_q.session_new_quota), _new_pool_avail))
            if _new_quota > 0:
                _all_new: list[dict] = []
                _seen_new: set[str] = set()
                _tier_rank = {"basic": 0, "core": 1, "advanced": 2}
                for k in info["decks"]:
                    for w in self.db.new_word_pool(deck_ids[k]):
                        key = (w.get("word") or "").strip().lower()
                        if not key or key in _seen_new:
                            continue
                        _seen_new.add(key)
                        w["_deck_key"] = k
                        _all_new.append(w)
                _all_new.sort(key=lambda w: (
                    _tier_rank.get(_tier_of(w.get("word") or ""), 9),
                    len(w.get("word") or ""), (w.get("word") or "").lower()))
                new_cards = self._new_block_order(_all_new[:_new_quota])
                new_ids = {int(c["id"]) for c in new_cards}

        combined = self._order_review_cards(review_cards, today) + extra_weak
        if new_cards:
            combined = combined + new_cards
        pin_cards = self._pin_cards_for_session(today, combined)
        if pin_cards:
            combined = pin_cards + combined
        pin_ids, pin_new_ids = self._pin_marks(combined)
        if dry_run:
            # 只读预览：只数卡，不构建完整卡片/记忆提示，避免首页被拖慢。
            _actual_new = len(set(new_ids) | set(pin_new_ids))
            return {
                "card_count": len(combined),
                "new_count": _actual_new,
                "review_count": len(combined) - _actual_new,
                "merged_round2": True,
            }
        modalities = flags.enabled("round_two_modalities", True)
        _round2_active = (self._pick_active_recall_ids(combined, new_ids)
                          if modalities else set())

        reason_map: dict[int, list[str]] = {}
        for c in combined:
            wid = c["id"]
            rs: list[str] = []
            if wid in pin_ids:
                rs.append("SEARCH_PIN")
                if wid in pin_new_ids:
                    rs.append("NEW_WORD")
            elif wid in new_ids:
                rs.append("NEW_WORD")
            elif wid in _recall_ids:
                rs.append("STALE_RECALL")
            elif wid in _due_ids:
                rs.append("FORMAL_DUE")
            elif wid in _weak_ids:
                rs.append("WEAK_BOOST")
            rs.append("MERGED_ROUND2")
            if c.get("_deck_key"):
                rs.append("MERGE_SRC_" + str(c["_deck_key"]).upper())
            try:
                if self.db._risk_band(c.get("_risk", 1.0)) == 0:
                    rs.append("HIGH_FORGETTING_RISK")
            except Exception:
                pass
            if int(c.get("_freq") or 0) >= 50:
                rs.append("HIGH_EXAM_FREQUENCY")
            if modalities:
                rs.append("ACTIVE_RECALL" if wid in _round2_active else "RECOGNITION")
            reason_map[wid] = rs

        is_spell = False
        if modalities:
            card_list = [self._card_item(c, is_spell, new_ids | pin_new_ids,
                                         c["id"] in _round2_active) for c in combined]
        else:
            card_list = [self._card_item(c, is_spell, new_ids | pin_new_ids, True)
                         for c in combined]
        for it in card_list:
            wid = it.get("word_id")
            if wid in _recall_ids:
                it["is_recall"] = True
            if wid in _weak_ids:
                it["is_weak"] = True
            if wid in reason_map:
                it["selection_reason"] = reason_map[wid]
            # 每张卡带来源池，前端/审计可区分中考与专升本核心
            for c in combined:
                if c["id"] == wid:
                    it["deck_key"] = c.get("_deck_key", "")
                    break

        plan = {
            "new_words": len(new_cards),
            "review_words": len(review_cards),
            "total_cards": len(combined),
            "suggest_break": flow == FlowState.COOLDOWN,
            "round": 1 if new_cards else 2,
            "pool": sum(x["pool"] for x in info["counts"].values()),
            "pool_learned": sum(x["covered"] for x in info["counts"].values()),
            "merged_round2": True,
            "merge_decks": list(info["decks"]),
            "merge_labels": dict(info["labels"]),
            "merge_targets": dict(info["targets"]),
            "merge_target": total_target,
            "merge_due": len(due_cards),
            "recall_target": recall_quota,
            "recall_words": len(recall_cards),
            "weak_boost": len(_weak_ids),
            "pinned_words": len(pin_cards),
            "rule_version": "2.1",
        }
        if new_cards:
            from .level import learned_count, level_info
            _li2 = level_info(learned_count(self.db))
            plan["level"] = _li2.level
            plan["new_daily"] = int(getattr(_q, "daily_new_target", 30) or 30)
            plan["review_daily"] = int(getattr(_q, "daily_review_target", 70) or 70)
            plan["new_tiers"] = {
                "basic": sum(1 for c in new_cards if _tier_of(c.get("word") or "") == "basic"),
                "core": sum(1 for c in new_cards if _tier_of(c.get("word") or "") == "core"),
                "advanced": sum(1 for c in new_cards if _tier_of(c.get("word") or "") == "advanced"),
            }
        if modalities:
            plan["active_recall"] = len(_round2_active)
            plan["recognition"] = sum(1 for c in combined
                                      if c["id"] not in new_ids
                                      and c["id"] not in _round2_active)
        plan["quota"] = {
            "daily_new_target": int(getattr(_q, "daily_new_target", 30) or 30) if new_cards else 0,
            "daily_review_target": total_target,
            "session_new_quota": len(new_cards),
            "session_review_quota": len(review_cards),
            "round_total": total_target,
            "quota_policy": "merged_round2",
        }

        # 合并会话归属专升本词库（固定 canonical），开新会话前把两库旧会话都收尾。
        canonical_id = deck_ids["zhuanshengben"]
        for did in set(deck_ids.values()):
            self._reset_open_sessions(did)
        sid = self.db.create_session(
            canonical_id, session_type.value, len(new_cards), len(review_cards),
            self.today_fn().isoformat() + " " +
            datetime.datetime.now().strftime("%H:%M:%S"))
        cards = []
        for pos, c in enumerate(combined):
            cards.append((c["id"], 1 if c["id"] in (new_ids | pin_new_ids) else 0, pos,
                          1 if c["id"] in _recall_ids else 0,
                          json.dumps(reason_map.get(c["id"], []),
                                     ensure_ascii=False)))
        self.db.add_session_cards(sid, cards)
        self.db.set_session_rule_version(sid, "2.1")
        return {
            "session_id": sid,
            "deck_key": "zhuanshengben",
            "session_type": session_type.value,
            "plan": plan,
            "flow_state": flow.value,
            "cards": card_list,
            "card_count": len(card_list),
            "carryover_count": 0,
            "merged_round2": True,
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
        # 二轮合并标准学习：仅标准学习、且两池都已进入二轮时启用。
        if (session_type == SessionType.NORMAL
                and campaign_level is None and endless_wave is None
                and new_words is None
                and deck_key in self.MERGE_ROUND_TWO_DECKS):
            _merge_info = self.merged_round_two_info()
            if _merge_info:
                return self._start_merged_round_two(_merge_info, session_type)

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
            _recall_cards = []           # V3 回访卡（非闯关分支赋值）
            _due_ids: set[int] = set()
            review_cards = []
            new_cards = selected
            new_ids = {w["id"] for w in selected} - learned_ids
            plan = {"new_words": len(new_ids), "review_words": len(learned_ids),
                    "total_cards": len(selected), "suggest_break": False,
                    "round": 1}
            flow = FlowState.NORMAL
        else:
            # COUNT 查询替代拉 1000 行再 len()
            due_avail = self.db.due_count(deck_id, today)
            new_avail = self.db.new_word_count(deck_id)
            # 学习等级递进(2026-09): 专升本固定 30/70(一轮 100), 其它按累计学词量递进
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
                # V2.1：统一配额决策（唯一入口 app/core/quota.py）
                # 新词跨轮累计扣减；BOOST/COOLDOWN 只在 quota 内生效一次
                from .quota import QUOTA_RULE_VERSION, calculate_session_quota
                _new_done = self.db.new_learned_today(deck_id, today)
                _rev_done = self.db.today_formal_review_count(deck_id, today)
                _extra_done = self.db.today_extra_practice_count(deck_id, today)
                q = calculate_session_quota(
                    deck_key, session_type,
                    today_new_count=_new_done,
                    today_formal_review_count=_rev_done,
                    today_extra_practice_count=_extra_done,
                    new_pool_remaining=new_avail,
                    due_pool_remaining=due_avail,
                    flow=flow, learned=_learned)
                plan["new_words"] = q.session_new_quota
                plan["review_words"] = q.session_review_quota
                plan["total_cards"] = plan["new_words"] + plan["review_words"]
                plan["quota"] = q.to_dict()
                plan["rule_version"] = QUOTA_RULE_VERSION
            # P2-2 冲刺模式: 用户指定新词量(量渐进, 复习量同步涨但永不超过到期量)
            if new_words is not None and new_avail > 0:
                n = max(1, min(int(new_words), new_avail))
                plan["new_words"] = n
                plan["review_words"] = min(due_avail, max(plan["review_words"], n * 2 + 3))
                plan["total_cards"] = plan["new_words"] + plan["review_words"]
                plan["suggest_break"] = False
            # 二轮复习（2026-11 用户设定）: core 池全部学过 → 新词归零、只刷复习；
            # 2026-12 起按薄弱度混合主动提取/识别，且到期不足时 float 不凑数；
            # 用户给词库加词后 learned<pool 自动回到一轮，不会卡死。
            _pool = self.db.pool_count(deck_id)
            _pool_learned = self.db.pool_covered_count(deck_id)   # 含跨库已学
            round_complete = _pool > 0 and _pool_learned >= _pool
            plan["round"] = 2 if round_complete else 1
            plan["pool"] = _pool
            plan["pool_learned"] = _pool_learned
            if round_complete:
                plan["new_words"] = 0
                if session_type == SessionType.NORMAL:
                    # 二轮无新词，新词配额并入复习；数量沿用各词库本轮目标
                    # （唯一来源 plans.round_total），与首页 totalTarget 口径一致
                    from .plans import round_total as _plans_round_total2
                    plan["review_words"] = _plans_round_total2(deck_key, _learned)
                    if "quota" in plan:
                        plan["quota"]["session_new_quota"] = 0
                        plan["quota"]["session_review_quota"] = plan["review_words"]
                        plan["quota"]["round_total"] = plan["review_words"]
                plan["total_cards"] = plan["review_words"]
                plan["suggest_break"] = False
            # ── 老词回访槽（2026-12-01 用户反馈「最开始的单词迟迟不出现」）──
            # 已掌握 / 长间隔的老词被 due_words 直接排除（mastered=1 或 due_date 在远期），
            # 最早学的词就永远不回来了。每轮预留约 15%（至少 5 张）给「最久没复习」的词：
            # stale_words 按 last_review 升序取 ≥21 天没看过的（含已掌握），
            # 放在复习队列最前面；答错会被状态机降级回正常队列。
            _recall_cards: list[dict] = []
            _recall_quota = 0
            if session_type in (SessionType.NORMAL, SessionType.SPELLING):
                _q = plan["review_words"]
                # 15% 给老词回访；小轮次（<10 张）不挤占，至少 3 张
                _recall_quota = max(3, int(round(_q * 0.15))) if _q >= 10 else 0
                plan["recall_target"] = _recall_quota      # 目标配额（平衡前），用于解释实际数
                if _recall_quota:
                    _cutoff = (self.today_fn() - datetime.timedelta(days=21)).isoformat()
                    # 多取 3 倍候选，用于「已掌握词占比 ≤50%」的平衡（V2.1）
                    _cand = self.db.stale_words(deck_id, _cutoff, _recall_quota * 3)
                    _mastered_cap = max(1, (_recall_quota + 1) // 2)
                    _m_taken = 0
                    for _c in _cand:
                        if len(_recall_cards) >= _recall_quota:
                            break
                        if _c.get("mastered"):
                            if _m_taken >= _mastered_cap:
                                continue
                            _m_taken += 1
                        _recall_cards.append(_c)
                    _recall_quota = len(_recall_cards)
            plan["recall_words"] = _recall_quota
            if "recall_target" not in plan:
                plan["recall_target"] = 0

            # 取卡：复习优先（按到期日），新词按 基础→核心→提高 + 长度 由易到难
            # 多取 20 张做缓冲：下面会剔掉「昨天被拉来凑数」的词，剔完再截回配额
            review_cards = self.db.due_words(
                deck_id, today, max(0, plan["review_words"] - _recall_quota) + 20)
            if _recall_cards:
                _rids = {c["id"] for c in _recall_cards}
                review_cards = [c for c in review_cards if c["id"] not in _rids]

            # 昨日「强化练习」凑数的词今天不再进队列（2026-12-01 用户反馈「一直出现」）：
            # 这批词昨天没到期、只是为了凑满 70 张被拉来，答得好也不改排程，
            # 今天按原到期日又出现 = 连续两天。跳过它们，等真正到期再复习。
            _y = (self.today_fn() - datetime.timedelta(days=1)).isoformat()
            _extra_y = self.db.extra_practice_ids_on(_y)
            if _extra_y:
                review_cards = [c for c in review_cards if c["id"] not in _extra_y]
            review_cards = review_cards[:max(0, plan["review_words"] - _recall_quota)]
            _due_ids = {c["id"] for c in review_cards}      # 真正的到期词（区别于补足卡）
            if _recall_cards:
                review_cards = _recall_cards + review_cards
            if session_type == SessionType.SPELLING:
                # 拼写训练只练"出现过的词"（学过的）——绝不引入新词（2026-09 用户要求）；
                # 拼写是主动回忆，练远期词同样有价值 → 不限制到期窗口
                new_cards = []
                if len(review_cards) < plan["review_words"]:
                    _have = {c["id"] for c in review_cards}
                    # 拼写训练是用户主动发起的练习，不受「最近 3 天」限制
                    review_cards += self.db.learned_words(
                        deck_id, plan["review_words"] - len(review_cards), _have,
                        today=today)
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]
            else:
                # 标准学习：到期不足时只补「未来 7 天内会到期」的词，
                # 不再从两个月后的词里硬凑复习量（2026-10 效率优化）
                if (len(review_cards) < plan["review_words"]
                        and (plan.get("round") != 2 or not flags.enabled("round_two_float", True))):
                    _have = {c["id"] for c in review_cards}
                    review_cards += self.db.learned_words(
                        deck_id, plan["review_words"] - len(review_cards), _have,
                        today=today, within_days=7, skip_reviewed_days=3)
                    # 7 天窗口仍不足（如中考到期词多为已掌握）→ 放宽到全部已学未掌握词，
                    # 但**排除今天已经复习过的**，避免同一批词当天反复出现
                    if len(review_cards) < plan["review_words"]:
                        _have = {c["id"] for c in review_cards}
                        review_cards += self.db.learned_words(
                            deck_id, plan["review_words"] - len(review_cards), _have,
                            today=today, skip_reviewed_days=3)
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]
                elif len(review_cards) < plan["review_words"]:
                    # 二轮 float：到期不足就提前结束，不再拿未到期词凑满 50/100
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]
                new_cards = (self._new_words_tiered(deck_id, plan["new_words"], flow)
                             if plan["new_words"] > 0 else [])
                # 新词池实际取不到（被短词/非纯字母过滤掉）时，差额用复习补足，
                # 保证每轮卡数 = 配额总数（2026-11 用户拍板一轮 100）
                if len(new_cards) < plan["new_words"]:
                    _deficit = plan["new_words"] - len(new_cards)
                    plan["new_words"] = len(new_cards)
                    _have2 = {c["id"] for c in review_cards}
                    review_cards += self.db.learned_words(
                        deck_id, _deficit, _have2, today=today, within_days=7,
                        skip_reviewed_days=3)
                    plan["review_words"] = len(review_cards)
                    plan["total_cards"] = plan["new_words"] + plan["review_words"]

        self._reset_open_sessions(deck_id)   # 开新会话前收尾旧会话（隔天过期/同日被替换）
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
        if campaign_level is not None or endless_wave is not None:
            # 闯关/无尽：保持关卡取词顺序，只把有图的排前
            combined = self._image_first(review_cards + new_cards)
        else:
            # 复习卡按研究排序（R 升序/有图优先/每日扰动/语义簇间隔/热身），
            # 新词卡有图优先；**分块不混搭**（2026-11 用户拍板：先 70 复习，后 30 新词）
            combined = (self._order_review_cards(review_cards, today)
                        + self._new_block_order(new_cards))
            # 回访卡均匀铺进复习块（2026-12-01）：不集中开头、不被排序挤掉，
            # 保证「最早学的词」在本轮里反复出现。
            if _recall_cards:
                _rids = {c["id"] for c in _recall_cards}
                _rec = [c for c in combined if c["id"] in _rids]
                _rev = [c for c in combined if c["id"] not in _rids and c["id"] not in new_ids]
                _new = [c for c in combined if c["id"] in new_ids]
                if _rec and _rev:
                    _step = max(1, len(_rev) // len(_rec))
                    _head_n = min(2, len(_rev))       # 前 2 张必须是最高风险到期词
                    _merged, _ri = list(_rev[:_head_n]), 0
                    for _i, _c in enumerate(_rev[_head_n:]):
                        if _ri < len(_rec) and _i % _step == 0:
                            _merged.append(_rec[_ri]); _ri += 1
                        _merged.append(_c)
                    _merged.extend(_rec[_ri:])
                    combined = _merged + _new
                else:
                    combined = _rec + _rev + _new
        # 昨日未完成续接（2026-12-01 用户要求）：把上一次跨天会话里没答过的卡
        # 排到最前，避免今天的 100 张新计划把「昨天还剩的几张」冲掉。
        carry_ids: list[int] = []
        if campaign_level is None and endless_wave is None and session_type in (SessionType.NORMAL, SessionType.MICRO):
            _left = self.db.last_unfinished_cards(deck_id, today, 50)
            if _left:
                _have = {c["id"] for c in combined}
                carry_ids = [w for w in _left if w in _have]
                if carry_ids:
                    _set = set(carry_ids)
                    combined = ([c for c in combined if c["id"] in _set]
                                + [c for c in combined if c["id"] not in _set])
        # 搜索加入 pin：标准学习注入（最多 3 张；新词按首学计，复习卡不改配额）
        pin_cards: list[dict] = []
        pin_ids: set[int] = set()
        pin_new_ids: set[int] = set()
        if (session_type == SessionType.NORMAL and campaign_level is None
                and endless_wave is None):
            pin_cards = self._pin_cards_for_session(today, combined)
            if pin_cards:
                pin_rev = [c for c in pin_cards if not c.get("_pin_new")]
                pin_new = [c for c in pin_cards if c.get("_pin_new")]
                if pin_rev:
                    combined = pin_rev + combined
                if pin_new:
                    _old_new_ids = set(new_ids)
                    _idx = next((i for i, c in enumerate(combined)
                                 if c["id"] in _old_new_ids), None)
                    if _idx is None:
                        combined = pin_new + combined
                    else:
                        combined = combined[:_idx] + pin_new + combined[_idx:]
                    for c in pin_new:
                        new_ids.add(c["id"])
                    # 一轮：pin 新词占当天新词配额的一个名额，不额外膨胀新词总数
                    if (plan.get("round") != 2 and int(plan.get("new_words") or 0) > 0
                            and len(new_ids) > int(plan.get("new_words") or 0)):
                        _added_new = {c["id"] for c in pin_new}
                        _to_drop: set[int] = set()
                        for c in reversed(combined):
                            if c["id"] in new_ids and c["id"] not in _added_new:
                                _to_drop.add(c["id"])
                                if len(_to_drop) >= len(new_ids) - int(plan["new_words"]):
                                    break
                        if _to_drop:
                            combined = [c for c in combined if c["id"] not in _to_drop]
                            new_ids -= _to_drop
                plan["pinned_words"] = len(pin_cards)
                plan["total_cards"] = len(combined)
        pin_ids, pin_new_ids = self._pin_marks(combined)
        plan.setdefault("pinned_words", 0)
        _recall_ids = {c["id"] for c in _recall_cards}

        # V3.1 薄弱词回灌（自适应闭环）：能力维度连续答错的已学词，以小配额插进本轮，
        # 专练主动提取/词义。约束：仅标准/微学习；最多 2 张；不占复习配额（额外）；
        # 不选到期词（避免被算成正式复习而改 FSRS）。
        _weak_ids: set[int] = set()
        if (campaign_level is None and endless_wave is None
                and session_type in (SessionType.NORMAL, SessionType.MICRO)
                and plan.get("review_words", 0) >= 10):
            _have_all = {c["id"] for c in combined} | {c["id"] for c in _recall_cards}
            _cands = self.db.ability_weak("recall", 8) + self.db.ability_weak("meaning", 8)
            for _w in _cands:
                if len(_weak_ids) >= 2:
                    break
                _wid = int(_w["word_id"])
                if _wid in _have_all or _wid in _due_ids:
                    continue
                _row = self.db._query(
                    "SELECT w.id, w.word, w.phonetic, w.meaning, w.example, w.example_cn,"
                    " w.example_video, w.mnemonic, r.due_date, r.interval_days,"
                    " COALESCE(r.stability,0), COALESCE(r.last_review,''),"
                    " COALESCE(w.exam_freq,0)"
                    " FROM words w JOIN review_state r ON r.word_id=w.id"
                    " WHERE w.id=? AND w.deck_id=? AND COALESCE(r.mastered,0)=0",
                    (_wid, deck_id))
                if not _row:
                    continue
                _r = _row[0]
                _d = self.db._word_dict(_r[:8])
                _d["due_date"] = _r[8]
                _d["interval_days"] = _r[9]
                _d["_freq"] = int(_r[12] or 0)
                _d["_days"] = 0
                _d["_risk"] = 1.0
                _weak_ids.add(_wid)
                _have_all.add(_wid)
                combined = combined + [_d]
            plan["weak_boost"] = len(_weak_ids)

        # 二轮自适应题型：薄弱词主动提取，其余识别；一轮保持原逻辑
        _round2_active: set[int] = set()
        if (campaign_level is None and endless_wave is None
                and session_type in (SessionType.NORMAL, SessionType.MICRO)
                and plan.get("round") == 2 and flags.enabled("round_two_modalities", True)):
            _round2_active = self._pick_active_recall_ids(combined, new_ids)
            plan["active_recall"] = len(_round2_active)
            plan["recognition"] = sum(1 for c in combined
                                      if c["id"] not in new_ids and c["id"] not in _round2_active)

        # V2.1 选择原因（可观测性）：每张卡为什么进入本轮，写入 session_cards.reason
        _reason_map: dict[int, list[str]] = {}
        for c in combined:
            wid = c["id"]
            if wid in pin_ids:
                rs = ["SEARCH_PIN"]
                if wid in pin_new_ids:
                    rs.append("NEW_WORD")
            elif wid in new_ids:
                rs = ["NEW_WORD"]
            elif wid in _recall_ids:
                rs = ["STALE_RECALL"]
            elif wid in _due_ids:
                rs = ["FORMAL_DUE"]
            elif wid in _weak_ids:
                rs = ["WEAK_BOOST"]
            else:
                rs = ["EXTRA_PRACTICE_FILL"]
            try:
                if self.db._risk_band(c.get("_risk", 1.0)) == 0:
                    rs.append("HIGH_FORGETTING_RISK")
            except Exception:
                pass
            if int(c.get("_freq") or c.get("exam_freq") or 0) >= 50:
                rs.append("HIGH_EXAM_FREQUENCY")
            if wid in carry_ids:
                rs.append("UNFINISHED_RESUME")
            if wid in _round2_active:
                rs.append("ACTIVE_RECALL")
            elif (plan.get("round") == 2 and wid not in new_ids
                  and flags.enabled("round_two_modalities", True)):
                rs.append("RECOGNITION")
            _reason_map[wid] = rs
        import json as _json
        for pos, c in enumerate(combined):
            cards.append((c["id"], 1 if c["id"] in new_ids else 0, pos,
                          1 if c["id"] in _recall_ids else 0,
                          _json.dumps(_reason_map.get(c["id"], []), ensure_ascii=False)))
        self.db.add_session_cards(sid, cards)
        self.db.set_session_rule_version(sid, plan.get("rule_version", "2.1"))

        # 直接复用已取数据组装卡列表，省掉一次 list_session_cards 全量查询
        is_spell = session_type == SessionType.SPELLING.value
        # 拼写门禁只锁「标准会话的复习卡」：新词首学不锁（合意难度原则），
        # 睡前/晨读/闯关/拼写训练保持原逻辑。
        gate = (not is_spell and campaign_level is None and endless_wave is None
                and session_type in (SessionType.NORMAL, SessionType.MICRO))
        if (gate and plan.get("round") == 2
                and flags.enabled("round_two_modalities", True)):
            card_list = [self._card_item(c, is_spell, new_ids | pin_new_ids,
                                         c["id"] in _round2_active) for c in combined]
        else:
            card_list = [self._card_item(c, is_spell, new_ids, gate) for c in combined]
        for it in card_list:
            wid = it.get("word_id")
            if wid in _recall_ids:
                it["is_recall"] = True
            if wid in _weak_ids:
                it["is_weak"] = True
            if wid in _reason_map:
                it["selection_reason"] = _reason_map[wid]

        return {
            "session_id": sid,
            "deck_key": deck_key,
            "session_type": session_type.value,
            "plan": plan,
            "flow_state": flow.value,
            "cards": card_list,
            "card_count": len(card_list),
            "carryover_count": len(carry_ids),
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
            # V2.1：接通回退链——顽固词 → 高风险到期词（标记来源，不混淆）
            words = bedtime_fallback_words(self.db, today,
                                           deck_key=deck_key or "zhuanshengben",
                                           limit=BEDTIME_MAX)
            kind = "due_fallback" if words else "none"
        if not words:
            raise ValueError("今天该复习的都清完了 🎉 睡个好觉，明天见")
        self._reset_open_sessions(deck_id)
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
            "source_kind": kind,       # stubborn | due_fallback
        }

    def start_morning_session(self, deck_key: str) -> dict:
        """次日晨复盘：睡前顽固词快速过一遍（睡眠整合后第一次提取）。数量可变(≤MORNING_MAX)。"""
        deck_id = self.db._deck_id(deck_key or "zhuanshengben")
        if deck_id is None:
            raise ValueError("词库不存在")
        today = self._today()
        words = stubborn_words(self.db, today, deck_key=deck_key or "zhuanshengben",
                               limit=MORNING_MAX)
        _kind = "stubborn"
        if not words:
            words = bedtime_fallback_words(self.db, today,
                                           deck_key=deck_key or "zhuanshengben",
                                           limit=MORNING_MAX)
            _kind = "due_fallback" if words else "none"
        if not words:
            raise ValueError("今天没有需要复盘的词 🎉")
        self._reset_open_sessions(deck_id)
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
            "source_kind": _kind,
        }

    def _new_block_order(self, cards: list) -> list:
        """新词块排序（V2.1）：**先按难度层分段**，层内才有图优先。

        入口的 cards 已按「基础→核心→提高」取好顺序，这里用稳定分组保持层序，
        避免「高难度有图词」被整体图片优先顶到「低难度无图词」前面。
        """
        if not cards:
            return cards
        from ..vocab_features import tier_of as _tier_of
        _ord = {"basic": 0, "core": 1, "advanced": 2}
        groups: dict[str, list] = {}
        for c in cards:
            t = _tier_of(c.get("word", ""))
            groups.setdefault(t, []).append(c)
        out: list = []
        for t in sorted(groups, key=lambda x: _ord.get(x, 1)):
            out += self._image_first(groups[t])
        return out

    def _image_first(self, cards: list) -> list:
        """把有配图的词排到前面。

        用户要求「打开卡片正面就能看到图」，所以出题顺序要让有图的先上。
        sorted 是稳定排序，同一组内仍保持原有的难度/语法顺序。
        """
        if not cards:
            return cards
        has = self._image_ids(cards)
        wid = lambda c: c.get("id") or c.get("word_id")
        return sorted(cards, key=lambda c: 0 if wid(c) in has else 1)

    def _image_ids(self, cards: list) -> set:
        """有「审核通过配图」的词 id 集合（排序次级键用，不改主排序）。"""
        if not cards:
            return set()
        wid = lambda c: c.get("id") or c.get("word_id")
        ids = [wid(c) for c in cards]
        qm = ",".join("?" * len(ids))
        try:
            rows = self.db._query(
                "SELECT id FROM words WHERE id IN (%s) AND "
                "(image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))" % qm, tuple(ids))
            return {r[0] for r in rows}
        except Exception:
            return set()

    # ---------- 队列排序（2026-11，研究依据见各方法注释） ----------
    REVIEW_WARMUP = 2   # 前 2 张热身：前 8 里最短/最熟且「低风险」的先上
    CLUSTER_GAP = 5     # 形近/同义词至少隔 5 张（前摄干扰控制）
    CLUSTER_MAX_DEFER = 3   # 因语义簇冲突最多后移 3 次，防止高危词被无限延迟

    ACTIVE_RECALL_SHARE = 0.25   # 默认上限；实际比例由 flags 控制，且只给有弱信号的词

    def _pick_active_recall_ids(self, cards: list, new_ids: set) -> set:
        """二轮自适应题型：从复习卡里挑出最需要的薄弱词做主动提取。

        识别（看词说义）是阅读优先项；只有历史易错/低稳定/低提取正确率的词
        才升级为主动提取（拼写门禁）。若没有弱信号，仍保留约 25% 抽查，
        避免整轮退化成只有再认。
        """
        ids = [c["id"] for c in cards if c["id"] not in new_ids]
        if not ids:
            return set()
        qm = ",".join("?" * len(ids))
        rows = self.db._query(
            "SELECT r.word_id, COALESCE(r.lapses,0), COALESCE(r.consecutive_wrong,0),"
            " COALESCE(r.stability,0), COALESCE(r.mastery_state,''),"
            " COALESCE(a.attempts,0), COALESCE(a.correct,0)"
            " FROM review_state r LEFT JOIN word_ability a"
            " ON a.word_id=r.word_id AND a.dim='recall'"
            " WHERE r.word_id IN (%s)" % qm, tuple(ids))
        info = {int(r[0]): r for r in rows}
        scored = []
        for c in cards:
            wid = c["id"]
            if wid in new_ids:
                continue
            r = info.get(wid)
            if not r:
                continue
            lapses, cw, stability, mstate, att, ok = (
                int(r[1] or 0), int(r[2] or 0), float(r[3] or 0),
                str(r[4] or ""), int(r[5] or 0), int(r[6] or 0))
            score = min(3, lapses) * 2 + min(2, cw) * 3
            if stability and stability < 3:
                score += 2
            if mstate == "relearning":
                score += 3
            if att >= 2 and (ok / max(1, att)) < 0.7:
                score += 2
            risk = c.get("_risk")
            if risk is not None and float(risk) < 0.5:
                score += 2
            scored.append((score, float(risk) if risk is not None else 1.0,
                           -int(c.get("_freq") or 0), wid))
        scored.sort(key=lambda x: (-x[0], x[1], x[2], x[3]))
        if flags.enabled("active_recall_weak_only", True):
            # F4：没有弱信号就不强制拼写（D1 已确认不考拼写产出时）
            scored = [x for x in scored if x[0] > 0]
            if not scored:
                return set()
        share = flags.number("active_recall_share", self.ACTIVE_RECALL_SHARE)
        q = max(1, int(round(len(ids) * max(0.0, min(1.0, share)))))
        return {x[3] for x in scored[:q]}

    def _order_review_cards(self, cards: list, today: str) -> list:
        """复习队列排序（研究依据 2026-11）:

        1) 可提取性 R 升序 = 最可能忘的先（Anki 官方 relative overdueness /
           Ascending retrievability；due_words/learned_words 已算好 _prio=R/freq）
        2) 同档内有图的先（保留「打开卡片就能看到图」，不影响风险顺序）
        3) 每日种子扰动：同一天稳定、隔天不同（Anki 官方警告：卡片总以同样
           顺序出现可被上下文猜测，记忆更弱）
        4) 形近/同义词至少隔 CLUSTER_GAP 张（Tinkham 1993/1997、Waring 1997、
           Nation 2000：语义聚类相邻产生前摄干扰）
        5) 前 REVIEW_WARMUP 张热身：前 8 张里最短、最熟的先上（Anki 官方
           easy-first 合理偏好；FSRS 模拟先易后难 retention 更稳）
        """
        if not cards:
            return cards
        img = self._image_ids(cards)
        wid = lambda c: c.get("id") or c.get("word_id")
        rnd = random.Random(today or "")
        for c in cards:
            c["_jit"] = rnd.random()
            c["_img"] = 0 if wid(c) in img else 1
            if c.get("_risk") is None:
                # 兼容旧数据：没有 _risk 时退回 _prio 估算风险档
                c["_risk"] = float(c.get("_prio", 1.0))
                c["_freq"] = int(c.get("exam_freq") or 0)
                c["_days"] = int(c.get("interval_days") or 0)
        # V2.1：风险档 → 频率 → 逾期天数 → 有图 → 日期扰动
        cards.sort(key=lambda c: (self.db._risk_band(c["_risk"]), -int(c.get("_freq") or 0),
                                  -int(c.get("_days") or 0), c["_img"], c["_jit"]))
        warm = self._pick_warmup(cards)
        # V2.1：热身不得挤后高危词——队首 len(warm) 张里只要含高危（band 0），
        # 本次就不做热身，保持风险顺序。
        if warm:
            _n = len(warm)
            for c in cards[:_n]:
                try:
                    if self.db._risk_band(c.get("_risk", 1.0)) == 0:
                        warm = []
                        break
                except Exception:
                    if float(c.get("_risk", 1.0)) < 0.5:
                        warm = []
                        break
        warm_ids = {id(c) for c in warm}
        rest = [c for c in cards if id(c) not in warm_ids]
        # 热身卡固定为前缀，其余卡按语义簇间隔插入（不与热身卡同簇相邻）
        ordered = self._spread_clusters(rest, prior=warm)
        for c in ordered:
            c.pop("_jit", None)
            c.pop("_img", None)
        return ordered

    def _spread_clusters(self, cards: list, prior: list | None = None) -> list:
        """同语义簇的卡至少隔 CLUSTER_GAP 张：冲突就往后放（贪心，有上限）。

        V2.1：每张卡最多后移 CLUSTER_MAX_DEFER 次；超过就强制出队，
        防止「高频/高危词因为同簇而几乎永远排不出去」。
        """
        out: list = list(prior or [])
        pending = list(cards)
        gap = max(1, int(self.CLUSTER_GAP))
        defer: dict[int, int] = {}
        while pending:
            pick = 0
            for i, c in enumerate(pending):
                cl = _clusters_of(c.get("word", ""))
                blocked = bool(cl) and any(cl & _clusters_of(x.get("word", ""))
                                           for x in out[-gap:])
                key = id(c)
                if not blocked:
                    pick = i
                    break
                defer[key] = defer.get(key, 0) + 1
                if defer[key] > self.CLUSTER_MAX_DEFER:
                    pick = i
                    break
            out.append(pending.pop(pick))
        return out

    def _pick_warmup(self, cards: list) -> list:
        """热身：从排序后前 8 张里选最多 2 张最短、最熟且不同簇的卡。"""
        n = int(self.REVIEW_WARMUP)
        if n <= 0 or len(cards) <= n + 2:
            return []
        head = cards[:8]
        # V2.1：热身只从「非高危档（band ≥ 1）」里选，避免把 R<0.5 的高危词挤后
        def _safe(c) -> bool:
            try:
                return self.db._risk_band(c.get("_risk", 1.0)) >= 1
            except Exception:
                return float(c.get("_risk", 1.0)) >= 0.5
        pool = [c for c in head if _safe(c)]
        if len(pool) < n:
            return []          # 没有足够安全卡就不做热身，保持风险顺序
        order = sorted(range(len(pool)),
                       key=lambda i: (len(pool[i].get("word", "")),
                                      -float(pool[i].get("_risk", 0.0))))
        warm: list = []
        for i in order:
            if len(warm) >= n:
                break
            cl = _clusters_of(pool[i].get("word", ""))
            if cl and any(cl & _clusters_of(x.get("word", "")) for x in warm):
                continue      # 热身卡自己也不同簇
            warm.append(pool[i])
        return warm

    def _card_item(self, c: dict, is_spell: bool, new_ids: set,
                   spell_gate: bool = False) -> dict:
        """单张卡组装（start_session / resume_session 共用）。

        spell_gate=True（标准会话的复习卡）时启用拼写门禁：
        word 不下发（正面不能出现拼写答案），word_secret 仅供前端即时
        判定与翻面展示；最终 quality 仍由 answer 服务端复判。
        """
        wid = c.get("id") or c.get("word_id")
        # 单字母词（a / I）不启用拼写门禁：半盲提示会给出第 1 个字母，整词已被提示完，
        # 没有空位可输入；这类词只考词义，不考拼写。
        gate = (bool(spell_gate) and not is_spell and wid not in new_ids
                and len(str(c.get("word") or "")) > 1)
        item = {
            "word_id": wid, "word": ("" if (is_spell or gate) else c["word"]),
            "spell_required": gate,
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
                "SELECT image_url, image_thumb, image_source, COALESCE(image_status,''),"
                " COALESCE(image_category,''), COALESCE(image_eligibility,'')"
                " FROM words WHERE id=? AND COALESCE(image_eligibility,'')<>'not_suitable_for_imaging' AND ("
                " image_status='approved' OR ((COALESCE(image_status,'')='') AND "
                " (image_manual=1 OR (image_manual IS NULL AND (image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)))))", (wid,))
            if _img and _img[0][0]:
                item["image_category"] = _img[0][4]
                item["image_eligibility"] = _img[0][5]
                if item["is_new"]:
                    # 初始学习：正面给图建立词义联系。
                    item["image_url"] = _img[0][0]
                    item["image_thumb"] = _img[0][1] or _img[0][0]
                    item["front_image_url"] = _img[0][0]
                else:
                    # 复习/测试/主动提取：提交前不把图片 URL 下发给客户端，避免从 payload 偷看。
                    item["image_hidden"] = True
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
        if (is_spell or gate) and c["word"]:
            item["audio_url"] = "/api/speech/audio?word=" + quote(c["word"]) + "&voice=en-US-JennyNeural&rate=%2B0%25"
            item["word_secret"] = c["word"]
        # 正式复习 vs 强化练习（到期不足时补的卡）：前端按此区分文案，
        # 服务端 answer() 用同一口径决定是否更新 FSRS 排程。
        try:
            _rs = self.db.get_review_state(wid)
            _due = str((_rs or {}).get("due_date") or "")
            item["formal_review"] = bool(item["is_new"]) or (not _due) or _due <= self._today()
        except Exception:
            item["formal_review"] = True
        if is_spell:
            item["review_modality"] = "spelling"
        elif gate:
            item["review_modality"] = "active_recall"
        elif item["is_new"]:
            item["review_modality"] = "new_learning"
        else:
            item["review_modality"] = "recognition"
        return item

    def resume_session(self, session_id: int) -> dict:
        """中途退出续学：返回会话剩余卡，接上次继续。

        逐卡重校验（会话快照可能已过期）：已在新会话学过的「新词」、今天已
        复习过的卡都会被丢弃，保证续学永远拿到当前真实该学的队列。
        """
        session = self.db.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.get("ended_at"):
            raise ValueError("这个会话已经结束，开个新的吧")
        deck_key = self.db._deck_key(session["deck_id"])
        if deck_key is None:
            raise ValueError("词库不存在")
        today = self._today()
        remaining = [dict(r) for r in self.db.session_remaining_cards(session_id)]
        remaining = [r for r in remaining if self._card_still_pending(r, today)]
        if not remaining:
            # 剩下的卡都已在别处学过 → 收尾结算，前端拿到提示后直接开新轮
            self._settle_and_close(session_id)
            raise ValueError("上次剩下的卡都已经学过了，已自动收尾，开始新的一轮吧")
        # 有配图的词排前面，保证卡片正面一打开就有图
        remaining = self._image_first(remaining)
        is_spell = session["session_type"] == SessionType.SPELLING.value
        _gate = (not is_spell
                 and session["session_type"] in (SessionType.NORMAL.value,
                                                 SessionType.MICRO.value))
        new_ids = {r["word_id"] for r in remaining if r["is_new"]}

        def _resume_gate(r):
            if not _gate:
                return False
            mod = self.db.card_modality_hint(session_id, r["word_id"])
            if mod == "recognition":
                return False
            if mod == "active_recall":
                return True
            return _gate

        card_list = [self._card_item(r, is_spell, new_ids, _resume_gate(r))
                     for r in remaining]
        # 全部原始卡（供背诵默写用）：续学后默写不能只剩没背完的词。
        # is_new 用实时复习状态重算，不再信创建时的旧快照。
        all_rows = self.db.list_session_cards(session_id)
        learned_ids = {w for w, in self.db._query(
            "SELECT word_id FROM review_state WHERE word_id IN (%s)"
            % ",".join("?" * len(all_rows)), tuple(r["word_id"] for r in all_rows))} \
            if all_rows else set()
        all_new = {r["word_id"] for r in all_rows if r["is_new"] and r["word_id"] not in learned_ids}
        # 默写用全部原始卡：不套拼写门禁（默写需要单词本体，门禁只锁背词卡）
        all_cards = [self._card_item(r, is_spell, all_new) for r in all_rows]
        _pool = self.db.pool_count(session["deck_id"])
        _learned = self.db.pool_covered_count(session["deck_id"])
        _merged = self.db.session_is_merged_round2(session_id)
        _plan = {"new_words": 0, "review_words": 0,
                 "total_cards": len(card_list), "suggest_break": False,
                 "due_remaining": 0,
                 "round": 2 if (_merged or (_pool > 0 and _learned >= _pool)) else 1}
        if _merged:
            _plan.update({
                "merged_round2": True,
                "merge_decks": list(self.MERGE_ROUND_TWO_DECKS),
                "merge_labels": dict(self.MERGE_LABELS),
            })
        return {
            "session_id": session_id,
            "deck_key": deck_key,
            "session_type": session["session_type"],
            "plan": _plan,
            "flow_state": "normal",
            "cards": card_list,
            "all_cards": all_cards,
            "card_count": len(card_list),
            "resumed": True,
            "merged_round2": _merged,
        }

    _TYPE_LABEL = {
        "normal": "标准学习",
        "micro": "闪电微学习",
        "spelling": "拼写训练",
        "bedtime": "睡前顽固词",
        "morning": "晨复盘",
    }

    def pending_session(self, deck_key: str) -> dict | None:
        """读取该词库「今天、进行中」的未完成会话（入口显示「继续上次」）。

        查询时顺手收尾隔天旧会话（统计补账 + 防旧快照残留）；
        剩余卡与 resume 同一套重校验，卡都学完就收尾并返回 None。
        """
        deck_id = self.db._deck_id(deck_key)
        if deck_id is None:
            return None
        today = self._today()
        # 二轮合并会话固定归属专升本词库：从任一合并入口都要能找到同一份续学进度。
        deck_ids = [deck_id]
        if deck_key in self.MERGE_ROUND_TWO_DECKS and self.merged_round_two_info():
            for _k in self.MERGE_ROUND_TWO_DECKS:
                _did = self.db._deck_id(_k)
                if _did is not None and _did not in deck_ids:
                    deck_ids.append(_did)
        for _did in deck_ids:
            for sid in self.db.open_sessions(_did):
                sess = self.db.get_session(sid) or {}
                if (sess.get("started_at") or "")[:10] != today:
                    self._settle_and_close(sid)   # 隔天旧会话：收尾结算
        sid = None
        for _did in deck_ids:
            _sid = self.db.unfinished_session(_did, today)
            if _sid is not None and (sid is None or _sid > sid):
                sid = _sid
        if sid is None:
            return None
        remaining = [r for r in self.db.session_remaining_cards(sid)
                     if self._card_still_pending(r, today)]
        if not remaining:
            self._settle_and_close(sid)
            return None
        session = self.db.get_session(sid) or {}
        stype = session.get("session_type") or "normal"
        _merged = self.db.session_is_merged_round2(sid)
        return {"session_id": sid, "remaining": len(remaining),
                "session_type": stype,
                "label": "二轮合并复习" if _merged else self._TYPE_LABEL.get(stype, "学习"),
                "merged_round2": _merged}

    def abandon_session(self, session_id: int) -> dict:
        """用户主动放弃未完成会话：收尾结算（已答题计入历史），不再提供续学。"""
        session = self.db.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.get("ended_at"):
            raise ValueError("这个会话已经结束")
        self._settle_and_close(session_id)
        return {"session_id": session_id, "abandoned": True}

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
               response_time_ms: int = 0, spelling: str = "",
               first_try_correct: int = -1, attempts: int = 1,
               saw_answer: int = 0, hints_used: int = 0) -> dict:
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

        # 拼写判定：
        # - 拼写训练会话：拼对=5、拼错=1（原逻辑）
        # - 标准会话的拼写门禁（2026-12 W1 解耦）：spelling 只写 spelling 能力，
        #   不再覆盖词义自评；拼写训练会话仍严格 5/1。服务端复判，防前端篡改。
        spell_ok = None
        if session["session_type"] == SessionType.SPELLING.value:
            real = (self.db.get_word_by_id(word_id) or {}).get("word", "")
            # 严格判定（2026-11 用户拍板）：大小写、连字符、空格都必须一致，只去首尾空白
            spell_ok = bool(real) and (spelling or "").strip() == real.strip()
            quality = 5 if spell_ok else 1
        elif (spelling or "").strip():
            # 2026-12 二轮优化：普通复习的拼写门禁只记 spelling 能力，
            # 不再把「词义会但拼错」强制打成 Again（拼写训练会话仍严格 5/1）。
            real = (self.db.get_word_by_id(word_id) or {}).get("word", "")
            spell_ok = bool(real) and (spelling or "").strip() == real.strip()
            if not flags.enabled("review_spelling_decoupled", True) and real and not spell_ok:
                quality = 1

        # 客观校准（2026-12）：点过「看答案」或首次提交错误后，自评不能算完美提取。
        # 看答案 → 最高 Hard(2)（不是真实回忆，标 wrong 并延迟重学）；
        # 首次错后自评 → 最多 Good(3)，禁止再用 Easy 拉长下次间隔。
        if int(saw_answer or 0) == 1:
            quality = min(int(quality or 0), 2)
        elif (first_try_correct is not None and int(first_try_correct) == 0
              and int(quality or 0) > 3):
            quality = 3

        # F3：记录本次复习开始前的预测可提取性（探针校准用，不参与调度）
        _probe_pred = None
        _probe_elapsed = 0.0
        if rs and rs.get("last_review"):
            _probe_pred = srs_retrievability(rs, self.today_fn())
            try:
                _lr = datetime.date.fromisoformat(str(rs["last_review"])[:10])
                _probe_elapsed = max(0.0, (self.today_fn() - _lr).days)
            except ValueError:
                _probe_elapsed = 0.0

        # FSRS 间隔重复：只有「正式复习」才走 FSRS 更新。        # FSRS 间隔重复：只有「正式复习」才走 FSRS 更新。
        # 强化练习（到期不足时从已学未到期词补的卡）不改 FSRS 时间线，
        # 否则等于把未来几天的到期日提前改写，污染真实排程（2026-11 审计 P0）。
        _today_iso = self.today_fn().isoformat()
        _is_formal = (rs is None or str(rs.get("due_date") or "") <= _today_iso
                      or self.db.card_is_recall(session_id, word_id)
                      or self.db.card_is_pin(session_id, word_id))
        if _is_formal:
            result = srs_review(rs, quality, self.today_fn())
            due_date = result["due_date"]
        else:
            # 强化练习：保留原调度，只记录本次表现（不改 due_date/stability/难度）
            result = {
                "interval_days": int(rs.get("interval_days") or 0),
                "due_date": str(rs.get("due_date") or _today_iso),
                "stability": float(rs.get("stability") or 0),
                "difficulty": float(rs.get("difficulty") or 0),
                "fsrs_state": int(rs.get("fsrs_state") or 1),
                "fsrs_step": int(rs.get("fsrs_step") or 0),
                "reps": int(rs.get("reps") or 0),
                "lapses": int(rs.get("lapses") or 0),
                "last_review": str(rs.get("last_review") or ""),
            }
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
        # 新词判定用实时状态：答题前无复习记录才是新词，不再信会话快照——
        # 防止隔天续学的旧卡把已学过的词重复计成「今天的新词」。
        # 重学卡沿用首次判定（首次答错已写入复习状态，rs 已存在）。
        old_ans = next((a for a in answers if a[1] == word_id), None)
        if in_retry and old_ans is not None:
            is_new = bool(old_ans[3])
        else:
            is_new = (bool(self.db.card_is_new(session_id, word_id))
                      and not self.db._rs_has_state(rs))
        consec_correct = (rs["consecutive_correct"] if rs else 0) + (1 if correct else 0)
        consec_wrong = (rs["consecutive_wrong"] if rs else 0) + (0 if correct else 1)
        if not correct:
            consec_correct = 0
        else:
            consec_wrong = 0

        # V3 掌握状态机（2026-12-01，与 FSRS 调度分离）：
        # learning → consolidating（间隔≥21 天的正式复习正确）→ long_term（再次延迟检验正确
        # 且 reps≥4 且 lapses=0）；任何正式复习 Again → relearning；relearning 正确 → learning。
        # long_term 不因非正式练习的错误降级（extra_practice 不参与状态机）。
        _prev_m = str(rs.get("mastery_state") or "learning") if rs else "learning"
        _prev_int = int(rs.get("interval_days") or 0) if rs else 0
        _prev_ml = int(rs.get("mastery_lapses") or 0) if rs else 0
        _is_spell_sess = session["session_type"] == SessionType.SPELLING.value
        if not correct and (_is_formal or _is_spell_sess):
            mastery_state = "relearning"
            mastery_lapses = int(result["lapses"])
        elif _prev_m == "relearning" and correct:
            mastery_state = "learning"
            mastery_lapses = int(result["lapses"])
        elif (correct and _is_formal and _prev_int >= MASTERED_INTERVAL_DAYS
              and result["interval_days"] >= MASTERED_INTERVAL_DAYS):
            # 连续两次间隔≥21 天的正式复习都正确 = 独立延迟检验通过；
            # lapses 只要从本轮 consolidating 起点起没有新增就允许 durable，
            # 不再要求历史累计 lapses==0（旧规则会让错过一次的词永久无法掌握）。
            if result["reps"] >= 4 and int(result["lapses"]) == _prev_ml:
                mastery_state = "long_term"
            else:
                mastery_state = "consolidating"
            mastery_lapses = int(result["lapses"])
        elif result["interval_days"] >= MASTERED_INTERVAL_DAYS and _prev_m not in ("long_term",):
            mastery_state = "consolidating"
            mastery_lapses = int(result["lapses"])
        else:
            mastery_state = _prev_m or "learning"
            mastery_lapses = _prev_ml if rs else int(result["lapses"])
        mastered = 1 if mastery_state == "long_term" else 0

        try:
            self.db.upsert_review_state(
                word_id, result["reps"], result["interval_days"], result["difficulty"],
                due_date, consec_correct, consec_wrong, mastered, commit=False,
                stability=result["stability"], difficulty=result["difficulty"],
                fsrs_state=result["fsrs_state"], fsrs_step=result["fsrs_step"],
                last_review=result["last_review"], reps=result["reps"], lapses=result["lapses"],
                mastery_state=mastery_state, mastery_src="fsrs",
                mastery_lapses=mastery_lapses,
            )

            _ans_at = self._now_str()
            if in_retry:
                # 重学卡：更新为最终结果，不再新增记录（同一词只算一次）
                self.db.update_answer(session_id, word_id, quality, response_time_ms,
                                      commit=False, answered_at=_ans_at,
                                      first_try_correct=first_try_correct,
                                      attempts=attempts, saw_answer=saw_answer,
                                      hints_used=hints_used)
            else:
                _event_type = ("spelling" if session["session_type"] == SessionType.SPELLING.value
                               else ("first_learn" if is_new
                                     else ("formal_review" if _is_formal else "extra_practice")))
                self.db.add_answer(session_id, word_id, quality, response_time_ms, is_new,
                                   commit=False, answered_at=_ans_at,
                                   event_type=_event_type, is_formal=_is_formal,
                                   first_try_correct=first_try_correct,
                                   attempts=attempts, saw_answer=saw_answer,
                                   hints_used=hints_used)

            # 延迟验证核销：到期的 24H/7D/30D 窗口用本次真实复习结果记 evidence
            try:
                if not is_new:
                    self.db.mark_delayed_for_word(
                        word_id, correct, quality, _ans_at, commit=False,
                        predicted_r=_probe_pred, elapsed_days=_probe_elapsed)
            except Exception:
                pass

            # F3：老词回访槽（≥21 天未见）的作答是独立保持探针，记录预测 vs 实测
            try:
                if (not is_new and _probe_pred is not None
                        and self.db.card_is_recall(session_id, word_id)):
                    self.db.record_retention_probe(
                        word_id, _ans_at, "stale_recall", _probe_elapsed,
                        _probe_pred, correct, quality, commit=False)
            except Exception:
                pass

            # V3 四维能力分账（2026-12-05）：只记录可解释的测试信号，不改 FSRS。
            #   meaning：非新词的复习/练习，quality>=3 视为识别正确
            #   recall ：门禁卡首答（first_try_correct）或拼写训练
            #   spelling：拼写训练/门禁的拼写判定
            # 新词首学不算「测试」，只排延迟验证（24H/7D/30D）。
            try:
                if is_new and rs is None:
                    self.db.schedule_delayed(word_id, _ans_at)
                elif not is_new:
                    self.db.record_ability(word_id, "meaning", correct, quality,
                                           mode=session["session_type"], source="study",
                                           ts=_ans_at)
                if _is_spell_sess:
                    self.db.record_ability(word_id, "spelling", bool(spell_ok), quality,
                                           mode="spelling", source="study", ts=_ans_at)
                    self.db.record_ability(word_id, "recall", correct, quality,
                                           mode="spelling", source="study", ts=_ans_at)
                else:
                    if spell_ok is not None and not is_new:
                        self.db.record_ability(word_id, "spelling", bool(spell_ok), quality,
                                               mode="gate", source="study", ts=_ans_at)
                    if int(first_try_correct) in (0, 1) and not is_new:
                        self.db.record_ability(word_id, "recall",
                                               int(first_try_correct) == 1, quality,
                                               mode="gate", source="study", ts=_ans_at)
            except Exception:
                # 能力分账失败不能阻断答题（主流程数据优先）
                pass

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

        # 搜索加入 pin：答过即从 pending 转 active；长期掌握则 released
        try:
            self.db.activate_pin(word_id, mastered)
        except Exception:
            pass

        done = next_card is None
        if next_card is not None:
            # 把下一张卡（含重学卡）补全成前端可直接渲染的完整卡片，服务端作为顺序权威
            is_spell = session["session_type"] == SessionType.SPELLING.value
            _gate = (not is_spell
                     and session["session_type"] in (SessionType.NORMAL.value,
                                                     SessionType.MICRO.value))
            if _gate:
                _mod = self.db.card_modality_hint(session_id, next_card["word_id"])
                if _mod == "recognition" and not self.db.card_in_retry(session_id, next_card["word_id"]):
                    _gate = False
                elif _mod == "active_recall":
                    _gate = True
            _nids = {next_card["word_id"]} if next_card.get("is_new") else set()
            next_card = self._card_item(next_card, is_spell, _nids, _gate)

        # 打错/不认识/模糊（quality<5，即 1 或 3）→ 自动加入生词库（V2.1 带原因）
        collected = False
        # V2.1：只有「忘记/很费力/拼错」（quality ≤ 3）才自动进生词本；
        # 旧规则 quality<5 把「正常想起(4)」也收进来，导致生词本膨胀（生产实测 70%）。
        if quality <= 3:
            try:
                _mode = "拼写训练" if session["session_type"] == SessionType.SPELLING.value else "背单词"
                # 收录原因：区分「完全不认识 / 首错 / 重学仍错 / 提示后答对 / 模糊」
                if quality <= 1:
                    _why = "完全不认识"
                elif in_retry:
                    _why = "重学仍答错"
                elif saw_answer:
                    _why = "提示后答对"
                elif int(attempts or 1) > 1:
                    _why = "首次答错"
                else:
                    _why = "模糊"
                _r = self.db.collect_word_by_id(word_id, source=f"{_mode}自动收录·{_why}",
                                                auto=True)
                collected = bool(_r.get("collected"))
            except Exception:
                collected = False
        # V2.1 生词本退出：正式答对且已达长期掌握 → 自动移出顽固词队列
        if correct and quality >= 4 and mastery_state == "long_term":
            try:
                self.db.release_word(word_id)
                collected = False
            except Exception:
                pass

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
            "spell_ok": spell_ok,   # None=非拼写卡；True/False=门禁或拼写训练判定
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
            # 答题统计按归属日写每日统计（跨午夜会话记到正确的天）
            self._settle_answers(session, seconds=seconds)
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
        今天若会话尚未结束（daily_stats 未落库）但已有逐卡答题，也算今天打过卡。
        """
        today = self.today_fn()
        since = (today - datetime.timedelta(days=365)).isoformat()
        dates = set(self.db.learning_activity_dates(since))
        if sum(self.db.today_answer_stats(today.isoformat()).values()) > 0:
            dates.add(today.isoformat())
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
        today = self._today()
        day = self.db.get_daily_stats(today) or {
            "date": today, "new_count": 0, "review_count": 0,
            "correct": 0, "wrong": 0, "study_seconds": 0}
        # 今日口径（2026-12-03 严谨化）：有逐卡记录就以**逐卡记录**为准，
        # 不再用 max(统计, 实时) —— max 会把历史虚高的统计值保留下来，掩盖问题。
        live = self.db.today_answer_stats(today)
        if sum(live.values()) > 0:
            day["new_count"] = live["new_count"]
            day["review_count"] = live["review_count"]
            day["correct"] = live["correct"]
            day["wrong"] = live["wrong"]
        return {
            "total_words": total,
            "learned_words": learned,
            "mastered_words": mastered,
            "learning_words": max(0, learned - mastered),
            "streak_days": self.calc_streak(),
            "today": day,
            "mastery_levels": {
                "未学习": total - learned,
                "学习中": max(0, learned - mastered),
                "已掌握": mastered,
            },
        }

    def daily_history(self, days: int = 7) -> list[dict]:
        return self.db.recent_days(days)
