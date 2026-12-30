# -*- coding: utf-8 -*-
"""语法练习 + 真题练习引擎（ADHD 对症设计）。

数据:
  - app/data/grammar_bank.json  138 题（52jingsai + VocaFlash ADHD 题库，含提示/口诀/难度/教程关联）
  - app/data/exam_bank.json     真题（新东方在线, 山东2022: 完形+阅读）

ADHD 设计:
  - 短题组：micro 5 题（约2分钟）/ normal 10 题；先易后难，先建立信心
  - 即时反馈：答完立即判题 + 解析 + 口诀 + 鼓励语
  - 卡壳可看提示：会话每题带 hint（不暴露答案）
  - 连胜彩蛋：连续答对 2/3/5/8 题有鼓励；答错温柔接住并自动入错题本
  - 完成小结：正确率 + 薄弱考点，便于下次针对性练
"""
import json
import logging
import random
import threading
from pathlib import Path
from typing import Optional

from . import flags
from .practice_notes import practice_meta

logger = logging.getLogger(__name__)

_DATA = Path(__file__).resolve().parent.parent / "data"

_DIFF_NAME = {1: "易", 2: "中", 3: "难"}


def _load(name: str):
    return json.loads((_DATA / name).read_text(encoding="utf-8"))


def _answerable(q: dict) -> bool:
    """题能否判题: 无选项(填空/翻译/写作→自评)或有正确答案的选择题。

    有选项但 correct_answer 空的题无法判对错 —— 选中任何项都会被判错,
    反复污染错题本(历史坑)。练习出题/组卷一律按此过滤。
    """
    return not (q.get("options") or {}) or bool((q.get("correct_answer") or "").strip())


def _encourage(streak: int, correct: bool) -> str:
    if correct:
        if streak >= 8:
            return "连对 8 题，学霸模式已开启！"
        if streak >= 5:
            return f"连对 {streak} 题，状态爆棚，保持住！"
        if streak >= 3:
            return f"连对 {streak} 题，手感来了，继续冲！"
        if streak >= 2:
            return "连对 2 题，手感来了！"
        return "很好！答对 1 题，热身完成。"
    return "没关系，错题已自动收进错题本，看解析记住它，下次就是送分题。"


class PracticeService:
    MAX_SESSIONS = 50  # 内存会话上限，防长时间运行泄漏

    def __init__(self, wrong_bank=None, db=None):
        self._lock = threading.Lock()
        self._grammar = None   # 惰性加载
        self._exams = None
        self._sessions: dict[int, dict] = {}
        self._next_id = 1
        self._wrong = wrong_bank  # 错题库（答错自动入库）
        self._db = db  # 练习会话持久化：服务重启不丢
        if db is not None:
            try:
                for row in db.all_practice_sessions():
                    try:
                        sid, _kind, state = row
                        sess = json.loads(state)
                        self._sessions[int(sid)] = sess
                        self._next_id = max(self._next_id, int(sid) + 1)
                    except Exception:
                        logger.debug("跳过损坏的练习会话记录 sid=%s", sid, exc_info=True)
                        continue
            except Exception:
                # 历史会话整体恢复失败 → 空会话起步(服务可正常用),但必须留痕
                logger.warning("练习会话历史恢复失败,将空会话起步", exc_info=True)

    # ---------- 数据 ----------

    @property
    def _bank(self) -> dict:
        if self._grammar is None:
            self._grammar = _load("grammar_bank.json")
        return self._grammar

    @property
    def _exam_bank(self) -> list[dict]:
        if self._exams is None:
            self._exams = _load("exam_bank.json")
        return self._exams

    def _ensure(self, session_id: int):
        """会话不在内存时从数据库恢复（重启/淘汰后仍可继续）。"""
        if session_id in self._sessions or self._db is None:
            return
        try:
            row = self._db.practice_session(session_id)
            if row:
                self._sessions[session_id] = json.loads(row[1])
        except Exception:
            # 单会话恢复失败: 会话不可继续但 API 不崩(降级为"会话不存在")
            logger.warning("练习会话 %s 恢复失败", session_id, exc_info=True)

    def _persist(self, session_id: int):
        sess = self._sessions.get(session_id)
        if sess is None or self._db is None:
            return
        try:
            self._db.upsert_practice_session(session_id, sess.get("kind", ""),
                                             json.dumps(sess, ensure_ascii=False))
        except Exception:
            # 写库失败 = 进度可能丢 → 必须留痕(历史 bug: 静默吞掉 3 周无人察觉)
            logger.warning("练习会话 %s 持久化失败(进度可能丢失)", session_id, exc_info=True)

    def _delete(self, session_id: int):
        if self._db is not None:
            try:
                self._db.delete_practice_session(session_id)
            except Exception:
                logger.debug("练习会话 %s 删除失败(残留无害)", session_id, exc_info=True)

    def _new_session_id(self) -> int:
        with self._lock:
            # 会话上限：只保留最近的 MAX_SESSIONS 个（已完成的旧会话不再需要）
            if len(self._sessions) >= self.MAX_SESSIONS:
                for old in sorted(self._sessions)[: len(self._sessions) - self.MAX_SESSIONS + 1]:
                    self._sessions.pop(old, None)
            sid = self._next_id
            self._next_id += 1
            return sid

    # ---------- 语法练习 ----------

    # 学习难度分组：词法 → 词汇 → 动词 → 从句 → 句式 → 浙江真题 → 其他（教程配套）
    _CAT_GROUP_ORDER = {"词法": 1, "词汇": 2, "动词": 3, "从句": 4,
                        "句式": 5, "浙江真题": 6, "其他": 7}

    @staticmethod
    def _cat_group(cat: str) -> str:
        if cat.startswith("浙江真题"):
            return "浙江真题"
        i = cat.find("·")
        return cat[:i] if i > 0 else "其他"

    def grammar_categories(self) -> list[str]:
        """考点按学习难度排序：先按学习阶段分组（词法→词汇→动词→从句→句式→真题），
        同组内按题目的平均难度（1 易 / 2 中 / 3 难）升序，让练习入口从易到难。"""
        diffs: dict[str, list[int]] = {}
        for q in self._bank["questions"]:
            c = q.get("category")
            if not c:
                continue
            diffs.setdefault(c, []).append(int(q.get("difficulty", 2) or 2))

        def _key(c: str):
            ds = diffs.get(c) or [2]
            avg = sum(ds) / len(ds)
            return (self._CAT_GROUP_ORDER.get(self._cat_group(c), 99), avg, c)

        return sorted(diffs.keys(), key=_key)

    def _seen_map(self, pool: list[dict]) -> dict:
        """{question_no: (seen, correct)}，只取本池内题目，避免全表读。"""
        if self._db is None:
            return {}
        try:
            all_seen = self._db.grammar_seen_map()
        except Exception:
            return {}
        nos = {q["no"] for q in pool}
        return {no: v for no, v in all_seen.items() if no in nos}

    @staticmethod
    def _tier_stats(seen_map: dict, pool: list[dict]) -> dict:
        """{difficulty: {seen, correct, acc}}：统计每个难度档的作答数与正确率。"""
        by_diff: dict[int, dict] = {}
        for q in pool:
            by_diff.setdefault(q.get("difficulty", 2), {"seen": 0, "correct": 0})
        for no, (seen, corr) in seen_map.items():
            q = next((x for x in pool if x["no"] == no), None)
            if q is None:
                continue
            st = by_diff.setdefault(q.get("difficulty", 2), {"seen": 0, "correct": 0})
            st["seen"] += seen
            st["correct"] += corr
        for st in by_diff.values():
            st["acc"] = round(st["correct"] / st["seen"], 3) if st["seen"] else 0.0
        return by_diff

    @staticmethod
    def _mastered_tiers(tier_stats: dict, min_seen: int = 8, min_acc: float = 0.85) -> set:
        """答过 >=8 次且正确率 >=85% 的难度档视为已掌握 → 优先跳过，不再反复出基础题。"""
        return {d for d, st in tier_stats.items()
                if st["seen"] >= min_seen and st["acc"] >= min_acc}

    def grammar_status(self) -> dict:
        """每个考点的题量/未做/待复习统计（前端展示剩余弹药）。"""
        all_seen = {}
        if self._db is not None:
            try:
                all_seen = self._db.grammar_seen_map()
            except Exception:
                logger.warning("语法作答记录读取失败,状态按全未做展示", exc_info=True)
        agg: dict[str, dict] = {}
        for q in self._bank["questions"]:
            if not q.get("answer"):
                continue
            c = q.get("category", "其他")
            st = agg.setdefault(c, {"total": 0, "unseen": 0, "review": 0})
            st["total"] += 1
            seen_t, corr = all_seen.get(q["no"], (0, 0))
            if seen_t == 0:
                st["unseen"] += 1
            else:
                acc = corr / seen_t
                if acc < 0.8:
                    st["review"] += 1
        total = {"total": sum(v["total"] for v in agg.values()),
                 "unseen": sum(v["unseen"] for v in agg.values()),
                 "review": sum(v["review"] for v in agg.values())}
        cats = [{"category": k, **v} for k, v in sorted(agg.items())]
        # WP10：推荐考点 = 待复习题最多（其次未做最多）的考点；无记录返回 null
        rec = None
        if cats:
            best = max(cats, key=lambda x: (x["review"], x["unseen"], -x["total"]))
            if best["review"] > 0 or best["unseen"] > 0:
                rec = {"category": best["category"], "review": best["review"],
                       "unseen": best["unseen"]}
        return {"total": total, "categories": cats, "recommended": rec}

    def start_grammar(self, category: Optional[str] = None, count: Optional[int] = None,
                      mode: str = "normal") -> dict:
        """开始语法练习。mode: micro(5题)/normal(10题)；count 显式指定时优先。
        智能选卷（ADHD + 反重复 + 严格先易后难）：
          1. 未做过的题优先（按难度升序，同难度随机）——做过的题不再反复出现；
          2. 已掌握的难度档（答过>=8且正确率>=85%）整体跳过，越练越难；
          3. 题库某考点耗尽后，才轮复习题——按正确率升序，错得最多的先复习。"""
        if count is None:
            count = 5 if mode == "micro" else 10
        count = max(1, min(count, 50))
        pool_all = [q for q in self._bank["questions"]
                    if (not category or q.get("category") == category) and q.get("answer")]
        seen_map = self._seen_map(pool_all)
        tier_stats = self._tier_stats(seen_map, pool_all)
        mastered = self._mastered_tiers(tier_stats)
        due_set = set()
        if flags.enabled("grammar_spacing", True) and self._db is not None:
            try:
                due_set = self._db.grammar_due_nos()
            except Exception:
                due_set = set()
        candidates = [q for q in pool_all
                      if q.get("difficulty", 2) not in mastered or q["no"] in due_set]
        if len(candidates) < count:
            candidates = pool_all
        random.shuffle(candidates)

        def _sort_key(q):
            seen_t, corr = seen_map.get(q["no"], (0, 0))
            acc = (corr / seen_t) if seen_t else 0.0
            # 学习难度升序（易→中→难）优先，保证整轮严格先易后难；
            # 同难度内：到期 → 未做 → 其余，再按正确率低的先复习。
            if q["no"] in due_set:
                pri = 0
            elif q["no"] not in seen_map:
                pri = 1
            else:
                pri = 2
            return (q.get("difficulty", 2), pri, acc)
        candidates.sort(key=_sort_key)
        pool = candidates[:count]
        new_count = sum(1 for q in pool if q["no"] not in seen_map)
        questions = []
        for q in pool:
            item = {"no": q["no"], "question": q["question"], "options": q["options"],
                    "hint": q.get("hint", ""), "difficulty": q.get("difficulty", 2),
                    "category": q.get("category", ""),
                    "is_new": q["no"] not in seen_map,
                    "is_due": q["no"] in due_set}
            if q.get("tutorial_id"):
                item["tutorial_id"] = q["tutorial_id"]
            item.update(practice_meta(q))
            questions.append(item)
        sid = self._new_session_id()
        self._sessions[sid] = {
            "kind": "grammar", "questions": pool,
            "answered": {}, "order": [q["no"] for q in pool],
            "streak": 0, "correct_count": 0,
        }
        self._persist(sid)
        return {"session_id": sid, "total": len(pool), "category": category,
                "mode": mode, "est_minutes": round(len(pool) * 0.35, 1),
                "new_count": new_count, "review_count": len(pool) - new_count,
                "questions": questions}

    def answer_grammar(self, session_id: int, question_no: int, choice: str) -> dict:
        self._ensure(session_id)
        sess = self._sessions.get(session_id)
        if sess is None or sess["kind"] != "grammar":
            raise ValueError(f"练习会话不存在: {session_id}")
        if question_no in sess["answered"]:
            raise ValueError(f"题 {question_no} 已作答")
        q = next((x for x in sess["questions"] if x["no"] == question_no), None)
        if q is None:
            raise ValueError(f"题不存在: {question_no}")
        if choice not in q["options"]:
            raise ValueError(f"非法选项: {choice}")
        correct = choice == q["answer"]
        sess["answered"][question_no] = choice
        if correct:
            sess["streak"] += 1
            sess["correct_count"] += 1
        else:
            sess["streak"] = 0
            _wc = {}
            if self._db is not None:
                try:
                    from ..core.word_tools import collect_question_words
                    _wc = collect_question_words(self._db, q.get("question", ""), q.get("options", {}), "语法错题·" + q.get("category", ""))
                except Exception:
                    _wc = {}
            if self._wrong is not None:
                # 提示/口诀一并带入错题本解析
                exp = q.get("explanation", "")
                if q.get("mnemonic"):
                    exp = (exp + "\n" + q["mnemonic"]) if exp else q["mnemonic"]
                if q.get("hint"):
                    exp = (exp + "\n（提示：" + q["hint"] + "）") if exp else q["hint"]
                self._wrong.add_auto(
                    question=q["question"], options=q["options"],
                    correct_answer=q["answer"], user_answer=choice,
                    explanation=exp,
                    source_desc=f"语法练习·{q.get('category', '')}", category=q.get("category", ""))
        # 记录作答：用于去重 + 难度掌握度 + 薄弱复习
        if self._db is not None:
            try:
                self._db.record_grammar_answer(q["no"], correct)
            except Exception:
                logger.warning("语法作答统计写库失败(no=%s)", q.get("no"), exc_info=True)
        self._persist(session_id)
        answered = len(sess["answered"])
        total = len(sess["order"])
        done = answered >= total
        res = {
            "correct": correct,
            "your_answer": choice,
            "correct_answer": q["answer"],
            "category": q.get("category", ""),
            "translation": q.get("translation", ""),
            "explanation": q.get("explanation", ""),
            "hint": q.get("hint", ""),
            "mnemonic": q.get("mnemonic", ""),
            "difficulty": q.get("difficulty", 2),
            "difficulty_name": _DIFF_NAME.get(q.get("difficulty", 2), "中"),
            "tutorial_id": q.get("tutorial_id"),
            "collected_words": (locals().get("_wc") or {}).get("collected", 0),
            "streak": sess["streak"],
            "encouragement": _encourage(sess["streak"], correct),
            "progress": {"answered": answered, "total": total},
            "done": done,
        }
        if done:
            res["summary"] = self._summary(sess)
            self._delete(session_id)
        return res

    def _summary(self, sess: dict) -> dict:
        correct = sess.get("correct_count", 0)
        wrong = len(sess["answered"]) - correct
        acc = round(correct / len(sess["answered"]) * 100, 1) if sess["answered"] else 0
        # 薄弱考点：答错的 category 按次数统计
        weak = {}
        for no, ch in sess["answered"].items():
            q = next((x for x in sess["questions"] if x["no"] == no), None)
            if q and ch != q["answer"]:
                c = q.get("category", "其他")
                weak[c] = weak.get(c, 0) + 1
        weak_sorted = [{"category": k, "wrong": v} for k, v in
                       sorted(weak.items(), key=lambda x: -x[1])]
        return {
            "correct": correct, "wrong": wrong,
            "accuracy": acc, "best_streak": sess.get("best_streak", sess.get("streak", 0)),
            "weak_categories": weak_sorted,
            "message": self._summary_message(acc, wrong),
        }

    @staticmethod
    def _summary_message(acc: float, wrong: int) -> str:
        if wrong == 0:
            return "全对！今天的语法手感满分，奖励自己休息 2 分钟吧。"
        if acc >= 80:
            return f"正确率 {acc}%，已经很稳了！错 {wrong} 题，去错题本把薄弱考点清掉。"
        if acc >= 60:
            return f"正确率 {acc}%，有基础但还不牢，建议回到对应教程再过一遍口诀。"
        return f"正确率 {acc}%，别灰心——先看教程再练，错题本里都是你的提分弹药。"


    # ---------- 自建题库（拍照识别添加试题后练习） ----------

    def custom_status(self) -> dict:
        """自建题库总览：total 总题数 + sets 按套（文档）分组。"""
        if self._db is None:
            return {"total": 0, "sets": []}
        return {"total": self._db.count_custom_questions(),
                "sets": self._db.custom_sets()}

    def start_custom_from_items(self, pool: list[dict], source: str = "",
                                 mode: str = "compose") -> dict:
        """组卷入口：直接用已抽出的题目列表创建习习会话（超星式组卷后立即开练）。"""
        if self._db is None:
            raise ValueError("自建题库不可用")
        if not pool:
            raise ValueError("这个组合没找到题")
        # 有选项但未导入答案的选择题无法判题(选中任何项都判错) → 从组卷池剔除
        answerable = [q for q in pool if _answerable(q)]
        if not answerable:
            raise ValueError("这个组合抽到的选择题都还没导入答案,无法判题。"
                             "请先在各套卷上传答案文档,或换个组合再试。")
        pool = answerable
        questions = []
        for q in pool:
            has_opts = bool(q.get("options"))
            item = {
                "no": q["id"], "question": q["question"],
                "options": q.get("options", {}) if has_opts else {},
                "type": "selfcheck" if not has_opts else "choice",
                "hint": "", "difficulty": q.get("difficulty", 2) or 2, "is_new": True,
                "category": q.get("category", "自建题") or "自建题",
                "qtype": q.get("qtype", "") or "",
            }
            if q.get("context"):
                item["context"] = q["context"]
            if not has_opts:
                item["answer"] = q.get("correct_answer", "")
            questions.append(item)
        sid = self._new_session_id()
        self._sessions[sid] = {
            "kind": "custom", "questions": pool,
            "answered": {}, "order": [q["id"] for q in pool],
            "streak": 0, "correct_count": 0,
        }
        self._persist(sid)
        return {"session_id": sid, "total": len(pool), "mode": mode,
                "source": source, "est_minutes": round(len(pool) * 0.35, 1),
                "new_count": len(pool), "review_count": 0,
                "questions": questions}

    def start_custom(self, count: Optional[int] = None, source: str = None) -> dict:
        """开始自建题库练习：一个文档 = 一套，可按 source（套名）过滤。"""
        if self._db is None:
            raise ValueError("自建题库不可用")
        items = self._db.custom_questions(limit=100000, offset=0)
        if source is not None:
            source = (source or "").strip()
            items = [it for it in items if (it.get("source") or "") == source]
            if not items:
                raise ValueError("这套还没有题：先「文档导入」或「拍照识别添加」")
            # 套卷模式: 有选项但未导入答案的选择题无法判题 → 整卷拦截,引导先导入答案
            blocked = sum(1 for it in items if not _answerable(it)
                          and (it.get("options") or {}))
            if blocked:
                raise ValueError(
                    f"本套还有 {blocked} 道选择题未导入答案,无法判题。"
                    "请先在该套卡片点「答案导入」上传答案文档,"
                    "或到「题目管理」逐题补答案后再练。")
        else:
            # 随机模式: 只从可判池(带答案选择题 + 无选项自评题)抽题,无答案选择题跳过
            items = [it for it in items if _answerable(it)]
            if not items:
                raise ValueError("题库里的选择题都还没导入答案,无法判题。"
                                 "请先在对应套卷上传答案文档,或先做「语法练习/真题练习」。")
        if count is None:
            if source is not None:
                count = len(items)  # 一个文档 = 一套：整套练
            else:
                count = min(len(items), 10)
        count = max(1, min(count, 50))
        if source is not None:
            # 套卷按文档原顺序练习（像做卷子）；全部练习才随机
            pool = list(reversed(items))[:count]
        else:
            random.shuffle(items)
            pool = items[:count]
        questions = []
        for q in pool:
            has_opts = bool(q.get("options"))
            item = {
                "no": q["id"], "question": q["question"],
                "options": q.get("options", {}) if has_opts else {},
                "type": "selfcheck" if not has_opts else "choice",
                "hint": "", "difficulty": q.get("difficulty", 2) or 2, "is_new": True,
                "category": q.get("category", "自建题") or "自建题",
                "qtype": q.get("qtype", "") or "",
            }
            if q.get("context"):
                item["context"] = q["context"]
            if not has_opts:
                # no-option question (translation/writing/fill): show reference answer
                item["answer"] = q.get("correct_answer", "")
            questions.append(item)
        sid = self._new_session_id()
        self._sessions[sid] = {
            "kind": "custom", "questions": pool,
            "answered": {}, "order": [q["id"] for q in pool],
            "streak": 0, "correct_count": 0,
        }
        self._persist(sid)
        return {"session_id": sid, "total": len(pool), "mode": "custom",
                "source": source, "est_minutes": round(len(pool) * 0.35, 1),
                "new_count": len(pool), "review_count": 0,
                "questions": questions}

    def answer_custom(self, session_id: int, question_no: int, choice: str = None,
                      rating: int = None) -> dict:
        self._ensure(session_id)
        sess = self._sessions.get(session_id)
        if sess is None or sess["kind"] != "custom":
            raise ValueError(f"练习会话不存在: {session_id}")
        if question_no in sess["answered"]:
            raise ValueError(f"题 {question_no} 已作答")
        q = next((x for x in sess["questions"] if x["id"] == question_no), None)
        if q is None:
            raise ValueError(f"题不存在: {question_no}")
        has_opts = bool(q.get("options"))
        if has_opts:
            if choice not in q["options"]:
                raise ValueError(f"非法选项: {choice}")
            correct = choice == q.get("correct_answer", "")
            your_answer = choice
            sess["answered"][question_no] = choice
        else:
            # 无选项题（填空/翻译/写作）：自评模式
            if rating is None:
                raise ValueError("自评题请先选择“记住了/没记住”")
            correct = rating == 1
            your_answer = "记住了" if correct else "没记住"
            sess["answered"][question_no] = {"rating": rating, "correct": correct}
        if correct:
            sess["streak"] += 1
            sess["correct_count"] += 1
        else:
            sess["streak"] = 0
            _wc = {}
            if self._db is not None:
                try:
                    from ..core.word_tools import collect_question_words
                    _wc = collect_question_words(self._db, q.get("question", ""), q.get("options", {}), "自建错题·" + q.get("category", ""))
                except Exception:
                    _wc = {}
            # 自建题答错也进错题本（大题干作为 context）
            # 取库里最新题干/大题干：旧会话快照的分段可能过时，避免把拆碎版写回错题本
            fq = q
            if self._db is not None:
                try:
                    fq = self._db.custom_question(q.get("id")) or q
                except Exception:
                    fq = q
            if self._wrong is not None:
                try:
                    self._wrong.add_auto(
                        question=fq.get("question") or f"第 {fq.get('id', '?')} 题",
                        options=fq.get("options") or {},
                        correct_answer=fq.get("correct_answer", ""),
                        user_answer=your_answer,
                        explanation=fq.get("explanation", ""),
                        category=fq.get("category", "自建题") or "自建题",
                        context=fq.get("context", ""),
                        source_desc="自建题库·" + (fq.get("source", "") or "手动录入"))
                except Exception:
                    logger.warning("自建题错题入库失败(题id=%s)", fq.get("id"), exc_info=True)
        self._persist(session_id)
        answered = len(sess["answered"])
        total = len(sess["order"])
        done = answered >= total
        res = {
            "correct": correct,
            "your_answer": your_answer,
            "correct_answer": q.get("correct_answer", ""),
            "category": q.get("category", "自建题"),
            "explanation": q.get("explanation", ""),
            "streak": sess["streak"],
            "encouragement": _encourage(sess["streak"], correct),
            "collected_words": (locals().get("_wc") or {}).get("collected", 0),
            "progress": {"answered": answered, "total": total},
            "done": done,
        }
        if done:
            res["summary"] = self._custom_summary(sess)
            self._delete(session_id)
        return res

    def _custom_summary(self, sess: dict) -> dict:
        correct = sess.get("correct_count", 0)
        wrong = len(sess["answered"]) - correct
        acc = round(correct / len(sess["answered"]) * 100, 1) if sess["answered"] else 0
        weak = {}
        for no, ch in sess["answered"].items():
            q = next((x for x in sess["questions"] if x["id"] == no), None)
            if q is None:
                continue
            if isinstance(ch, dict):
                is_wrong = not ch.get("correct", False)
            else:
                is_wrong = ch != q.get("correct_answer", "")
            if is_wrong:
                cat = q.get("category", "自建题") or "自建题"
                weak[cat] = weak.get(cat, 0) + 1
        weak_sorted = [{"category": k, "wrong": v} for k, v in
                       sorted(weak.items(), key=lambda x: -x[1])]
        return {
            "correct": correct, "wrong": wrong,
            "accuracy": acc, "best_streak": sess.get("best_streak", sess.get("streak", 0)),
            "weak_categories": weak_sorted,
            "message": self._summary_message(acc, wrong),
        }

    # ---------- 真题练习 ----------

    def resume(self, session_id: int) -> dict:
        """恢复未完成会话：从持久化会话重建卡列，返回未答题与已答标记。"""
        self._ensure(session_id)
        sess = self._sessions.get(session_id)
        if sess is None:
            raise ValueError(f"习习会话不存在: {session_id}")
        kind = sess["kind"]
        answered = sess.get("answered", {})
        answered_nos = [str(k) for k in answered.keys()]
        ans_set = set(answered_nos)
        questions = []
        first_no = None
        # 自建题：恢复时以库里最新题干/大题干为准（旧会话快照可能分段过时/缺缩进）
        fresh_custom = {}
        if kind == "custom" and self._db is not None:
            try:
                for cq in self._db.custom_questions(limit=100000):
                    fresh_custom[cq["id"]] = cq
            except Exception:
                fresh_custom = {}
        for q in sess["questions"]:
            if kind == "custom":
                no = q["id"]
                fq = fresh_custom.get(no) or q
                has_opts = bool(fq.get("options"))
                item = {"no": no, "question": fq.get("question", ""),
                        "options": fq.get("options", {}) if has_opts else {},
                        "type": "selfcheck" if not has_opts else "choice",
                        "hint": "", "difficulty": fq.get("difficulty", 2) or 2,
                        "is_new": True, "category": fq.get("category", "自建题") or "自建题",
                        "qtype": fq.get("qtype", "") or ""}
                if fq.get("context"):
                    item["context"] = fq["context"]
            elif kind == "exam":
                no = q.get("no")
                item = {"no": no, "question": q.get("question", ""),
                        "options": q.get("options", {}), "type": q.get("type", ""),
                        "chinese": q.get("chinese", ""), "outline": q.get("outline", ""),
                        "answer": q.get("answer", "")}
            else:  # grammar
                no = q.get("no")
                item = {"no": no, "question": q.get("question", ""),
                        "options": q.get("options", {}), "type": "choice",
                        "hint": q.get("hint", ""), "difficulty": q.get("difficulty", 2),
                        "is_new": q.get("is_new", True), "category": q.get("category", "")}
                if q.get("tutorial_id"):
                    item["tutorial_id"] = q["tutorial_id"]
                item.update(practice_meta(q))
            questions.append(item)
            if first_no is None and str(no) not in ans_set:
                first_no = no
        res = {"session_id": session_id, "kind": kind, "total": len(questions),
               "answered_count": len(answered), "answered_nos": answered_nos,
               "questions": questions, "first_no": first_no}
        if kind == "exam":
            res["format"] = sess.get("format", "choice")
            res["passage"] = sess.get("section_passage", "")
            res["options"] = sess.get("pool", [])
            res["section_type"] = sess.get("section_type", "")
            res["title"] = sess.get("source_desc", "")
        return res

    def list_exams(self) -> list[dict]:
        # P2-3: 每卷在错题本里的错题数(真题错题重练入口数据; 一次性聚合, 避免逐卷查询)
        wrong_map: dict[str, dict] = {}
        try:
            if self._db is not None:
                for r in self._db._query(
                        "SELECT source_desc, COUNT(*), SUM(CASE WHEN mastered=1 THEN 1 ELSE 0 END)"
                        " FROM wrong_questions WHERE source_type='auto' AND source_desc != ''"
                        " GROUP BY source_desc"):
                    wrong_map[r[0]] = {"total": r[1], "unmastered": r[1] - (r[2] or 0)}
        except Exception:
            wrong_map = {}
        out = []
        for e in self._exam_bank:
            sections = []
            for i, sec in enumerate(e["sections"]):
                qs = sec.get("questions") or []
                sections.append({
                    "section_id": f"{e['source']}__{i}",
                    "type": sec["type"], "title": sec["title"],
                    "question_count": len(qs),
                    # P0-2: 整节无答案(无解析条目) → 前端灰标, 后端拒绝开练
                    "has_answer": self._sec_answerable(sec),
                })
            out.append({"source": e["source"], "title": e["title"], "year": e["year"],
                        "province": e["province"], "sections": sections,
                        "wrong": wrong_map.get(e["title"], {"total": 0, "unmastered": 0})})
        return out

    @staticmethod
    def _sec_answerable(sec: dict) -> bool:
        """节内题目是否都能判题: 无选项(自评/翻译写作)或有答案; 有选项且全无答案 → False。

        exam 题 dict 键为 answer; options 为空视为自评(不需要答案)。
        """
        def _flatten(qs):
            for q in qs:
                if isinstance(q, dict) and "question" in q:
                    yield q
                elif isinstance(q, dict):
                    for v in q.values():
                        if isinstance(v, list):
                            yield from _flatten(v)
        items = list(_flatten(sec.get("questions") or []))
        if not items:
            return True
        pool = {str(o.get("key")) for o in (sec.get("options") or []) if isinstance(o, dict)}
        if pool:
            # 池化作答（七选五/选词填空）：答案必须落在选项池里，至少一题可判
            return any(q.get("answer") in pool for q in items)
        return all(not (q.get("options") or {}) or bool(q.get("answer")) for q in items)

    def suggest_passage_words(self, passage: str, limit: int = 8) -> list[dict]:
        """WP9：从阅读/完形原文提取未学词建议（不自动收藏，仅建议）。"""
        if not passage or self._db is None:
            return []
        try:
            from . import word_tools
            res = word_tools.extract_unknown_full(self._db, [passage], limit=max(1, limit))
            out = []
            for r in (res.get("words") or [])[:limit]:
                out.append({"word": r.get("word", ""), "meaning": r.get("meaning", ""),
                            "phonetic": r.get("phonetic", ""),
                            "exam_freq": r.get("exam_freq", 0)})
            return out
        except Exception:
            logger.debug("原文生词建议提取失败", exc_info=True)
            return []

    def start_exam(self, source: str, section_type: str = None,
                   section_id: str = None, count: Optional[int] = None) -> dict:
        """开启真题小节。section_id（source__索引）优先，能精确定位到某篇阅读/七选五/选词填空/
        完形填空/翻译/写作等具体小节；section_type 仅作兼容回退（同 type 多节时只取第一节）。"""
        exam = next((e for e in self._exam_bank if e["source"] == source), None)
        if exam is None:
            raise ValueError(f"真题不存在: {source}")
        section = None
        if section_id:
            parts = section_id.rsplit("__", 1)
            try:
                idx = int(parts[1]) if len(parts) == 2 else -1
            except ValueError:
                idx = -1
            if 0 <= idx < len(exam["sections"]):
                section = exam["sections"][idx]
            if section is None:
                raise ValueError(f"真题 {source} 无该小节: {section_id}")
        else:
            if not section_type:
                raise ValueError("请指定 section_id 或 section_type")
            section = next((s for s in exam["sections"] if s["type"] == section_type), None)
            if section is None:
                raise ValueError(f"真题 {source} 无 {section_type} 节")
        section_options = section.get("options", []) or []
        # 选项池去重（OCR 可能产生重复 key / 噪声条目）
        _dedup, _seen = [], set()
        for o in section_options:
            k = str(o.get("key") or "")
            if k and k not in _seen:
                _seen.add(k)
                _dedup.append(o)
        section_options = _dedup
        pool_keys = {str(o.get("key")) for o in section_options}
        if pool_keys:
            # 池化作答：只保留答案确实在选项池中的题（个别 OCR 缺选项的题跳过，不让用户踩坑）
            pool = [q for q in section["questions"] if q.get("answer") in pool_keys]
            skipped = len(section["questions"]) - len(pool)
        else:
            pool = [q for q in section["questions"] if q.get("answer") or not q.get("options")]
            skipped = len(section["questions"]) - len(pool)
        if not pool:
            # P0-2: 整节题目无答案(无解析来源条目) → 拒开, 避免每题必判错污染错题本
            raise ValueError("本小节题目尚未收录答案, 无法判题。请换有答案解析的套卷(如浙江官方完整卷)练习。")
        if count:
            pool = pool[:count]
        has_pool = bool(section_options)
        is_self = bool(pool) and not pool[0].get("options") and not has_pool
        if is_self:
            # 翻译/写作：自评模式（题目 + 参考答案）
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "type": q.get("type", ""), "chinese": q.get("chinese", ""),
                          "outline": q.get("outline", ""), "answer": q.get("answer", "")}
                         for q in pool]
            fmt = "selfcheck"
        elif has_pool:
            # 七选五 / 选词填空：选项池作答（section.options 为字母池）
            questions = [{"no": q["no"], "question": f"第 {q['no']} 空",
                          "options": {o["key"]: o.get("text", "") for o in section_options},
                          "answer": q.get("answer", "")} for q in pool]
            fmt = "banked"
        else:
            questions = [{"no": q["no"], "question": q.get("question", ""),
                          "options": q.get("options", {})} for q in pool]
            fmt = "choice"
        sid = self._new_session_id()
        self._sessions[sid] = {"kind": "exam", "questions": pool, "answered": {},
                               "streak": 0, "correct_count": 0, "format": fmt,
                               "section_title": section.get("title", ""),
                               "section_passage": section.get("passage", ""),
                               "section_type": section.get("type", ""),
                               "source_desc": exam.get("title", ""),
                               "pool": section_options}
        self._persist(sid)
        return {
            "session_id": sid, "source": source, "title": exam["title"],
            "section_type": section_type, "format": fmt,
            "passage": section.get("passage", ""),
            "options": section.get("options", []),
            "total": len(pool), "questions": questions, "skipped": skipped,
            "passage_word_suggestions": self.suggest_passage_words(
                section.get("passage", "") or "", limit=8),
        }

    def answer_exam(self, session_id: int, question_no: int, choice: str = None,
                    rating: int = None) -> dict:
        self._ensure(session_id)
        sess = self._sessions.get(session_id)
        if sess is None or sess["kind"] != "exam":
            raise ValueError(f"练习会话不存在: {session_id}")
        if question_no in sess["answered"]:
            raise ValueError(f"题 {question_no} 已作答")
        q = next((x for x in sess["questions"] if x["no"] == question_no), None)
        if q is None:
            raise ValueError(f"题不存在: {question_no}")
        if sess.get("format") == "banked":
            # 七选五 / 选词填空：从选项池选择（choice 即字母）
            if not choice or choice not in {o["key"] for o in (sess.get("pool") or [])}:
                raise ValueError(f"请从选项池中选择: {choice}")
            correct = choice == q["answer"]
            your_answer = choice
            sess["answered"][question_no] = choice
        elif q.get("options"):
            # 选择题模式
            if choice not in q["options"]:
                raise ValueError(f"非法选项: {choice}")
            correct = choice == q["answer"]
            your_answer = choice
            sess["answered"][question_no] = choice
        else:
            # 翻译/写作自评模式
            if rating is None:
                raise ValueError("自评题请先选择“记住了/没记住”")
            correct = rating == 1
            your_answer = "记住了" if correct else "没记住"
            sess["answered"][question_no] = {"rating": rating, "correct": correct}
        if correct:
            sess["streak"] += 1
            sess["correct_count"] += 1
        else:
            sess["streak"] = 0
            _wc = {}
            if self._db is not None:
                try:
                    from ..core.word_tools import collect_question_words
                    _wc = collect_question_words(self._db, q.get("question", ""), q.get("options", {}), "真题错题·" + (sess.get("section_title") or ""))
                except Exception:
                    _wc = {}
            if self._wrong is not None:
                # context = 大题干（阅读原文/完形短文/翻译材料/写作题目背景），
                # 子题干是本题，复习时两个都看才完整
                context = sess.get("section_passage", "") or ""
                if sess.get("section_type") == "writing" and q.get("outline"):
                    context = (context + "\n\n" + q["outline"]) if context else q["outline"]
                self._wrong.add_auto(
                    question=q.get("question") or f"第 {q.get('no', '?')} 空",
                    options=q.get("options", {}),
                    correct_answer=q.get("answer", ""), user_answer=your_answer,
                    source_desc=sess.get("source_desc", "真题练习") or "真题练习",
                    category=sess.get("section_title", "") or sess.get("section_type", ""),
                    context=context)
        # 真题作答落库（量化通关数据源）
        if self._db is not None:
            try:
                qtype = sess.get("section_type", "") or ""
                if sess.get("format") == "selfcheck":
                    self._db.record_selfcheck(qtype or "translation")
                else:
                    self._db.record_practice_answer(qtype or "reading", correct)
            except Exception:
                # 历史 bug 现场: 统计写库异常曾在此被静默吞掉 3 周(path 通关全卡死)。
                # 现在必须留痕 —— 统计失败 ≠ 可忽略
                logger.warning("真题作答统计写库失败(session=%s qtype=%s)",
                               session_id, sess.get("section_type", ""), exc_info=True)
        self._persist(session_id)
        answered = len(sess["answered"])
        total = len(sess["questions"])
        done = answered >= total
        res = {
            "correct": correct,
            "your_answer": your_answer,
            "correct_answer": q.get("answer", ""),
            "streak": sess["streak"],
            "encouragement": _encourage(sess["streak"], correct),
            "collected_words": (locals().get("_wc") or {}).get("collected", 0),
            "progress": {"answered": answered, "total": total},
            "done": done,
        }
        if done:
            res["summary"] = self._summary(sess)
            self._delete(session_id)
        return res
