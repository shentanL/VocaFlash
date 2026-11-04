# -*- coding: utf-8 -*-
"""句子翻译服务(2026-10)：英译汉 / 汉译英，用专升本词库造句，AI 按要点精判。

出题：预设句库(translate_sentences.json, 实词已校验在专升本词库内)，出过的不再出，按难度梯度(易→难)。
判定：AI 两步(提要点 → 逐点核对) + 意思优先(不因表达不地道判错) + 给改法 + 参考译文；无 AI 时降级自评。
"""
import datetime
import json
import os
import random
import re
from pathlib import Path

import httpx

_DATA = Path(__file__).resolve().parent.parent / "data"
_MODEL = "deepseek-chat"
_URL = "https://api.deepseek.com/chat/completions"
_TIMEOUT = 60

_SENT = None
_LEVEL_ORDER = {"easy": 0, "mid": 1, "hard": 2}
_LEVELS = ("easy", "mid", "hard")
# 难度进阶阶梯(按"已学句数"; 小学渣友好: 起步先不碰 hard 保护信心, 稳了再逐档加)
#   <100 句 → 3 易 + 2 中(打地基)
#   <300 句 → 2 易 + 2 中 + 1 难(开始挑战)
#   ≥300 句 → 1 易 + 2 中 + 2 难(冲 120+)
_MIX_STEPS = ((100, (3, 2, 0)), (300, (2, 2, 1)))
_MIX_TOP = (1, 2, 2)


def difficulty_mix(n_done: int) -> tuple:
    """按已学句数给 (easy, mid, hard) 的每档取句数。"""
    for cap, mix in _MIX_STEPS:
        if n_done < cap:
            return mix
    return _MIX_TOP


_PHRASE_CN = None


def phrase_cn() -> dict:
    """固定搭配 → 中文意思(懒加载 zsb_phrases.json)。"""
    global _PHRASE_CN
    if _PHRASE_CN is None:
        _PHRASE_CN = {}
        p = _DATA / "zsb_phrases.json"
        if p.exists():
            try:
                for x in json.loads(p.read_text(encoding="utf-8")):
                    k = (x.get("phrase") or "").strip().lower()
                    if k:
                        _PHRASE_CN[k] = x.get("meaning", "")
            except Exception:
                pass
    return _PHRASE_CN


def grammar_rank(s: dict) -> int:
    """句子的语法难度分(越小越容易) —— 时态分 + 句法分。"""
    return (_TENSE_RANK.get(s.get("tense", ""), 2)
            + _GRAMMAR_RANK.get(s.get("grammar", ""), 0))


def grammar_target(n_done: int) -> int:
    """当前阶段该练的语法难度(随已学句数往上爬, 让语法真正由易到难)。"""
    for cap, tv in _GRAMMAR_STEPS:
        if n_done < cap:
            return tv
    return _GRAMMAR_TOP


_SENT_FILES = ("translate_sentences.json", "translate_phrases.json", "translate_extra.json")
# 语法难度序列(由易→难, 按主流教材/专升本考纲授课顺序) —— 让出题"语法也走易→难"
_TENSE_RANK = {
    "一般现在时": 1, "祈使句": 1, "there be": 1,
    "一般过去时": 2, "一般将来时": 3, "现在进行时": 3,
    "过去进行时": 4, "情态动词": 5, "被动语态": 6,
    "现在完成时": 7, "过去完成时": 8, "非谓语": 9, "虚拟语气": 10,
}
_GRAMMAR_RANK = {
    "简单句": 0, "并列句": 1, "比较结构": 2, "状语从句": 3,
    "定语从句": 4, "名词性从句": 5, "被动语态": 6, "非谓语": 7, "倒装强调句": 8,
}
# 语法进阶目标: 按已学句数给出"当前该练的语法难度"(学渣路径 —— 语法分跟着已学量往上爬)
#   已学 <60 → 2(一般现在时/简单句/并列句) ; <160 → 4(过去时、比较、状语从句)
#   <320 → 6(情态、被动、名词性从句) ; <600 → 8(完成时、非谓语) ; 之后 → 10+(虚拟/倒装)
_GRAMMAR_STEPS = ((60, 2), (160, 4), (320, 6), (600, 8))
_GRAMMAR_TOP = 11


def load_sentences() -> list[dict]:
    """合并句库(普通句 + 含固定搭配句), 统一编号(避免两库 id 冲突)。"""
    global _SENT
    if _SENT is None:
        items = []
        for fn in _SENT_FILES:
            p = _DATA / fn
            if p.exists():
                try:
                    items += json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    pass
        for i, s in enumerate(items):
            s["id"] = i + 1
        _SENT = items
    return _SENT


def _chat(prompt: str, max_tokens: int = 1200) -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not key:
        return ""
    for _ in range(4):
        try:
            r = httpx.post(_URL, headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"},
                           json={"model": _MODEL, "messages": [{"role": "user", "content": prompt}],
                                 "max_tokens": max_tokens, "temperature": 0.2},
                           timeout=_TIMEOUT, verify=False)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            continue
    return ""


def _find(sid: int):
    for s in load_sentences():
        if s.get("id") == sid:
            return s
    return None


_FUNC_WORDS = frozenset("""a an the of in on at for with from by about into
over under between after before during without within to
and or but so than as if when while because although though
it this that these those i you he she we they my your his her our their its
not no all any some each every both""".split())


def _skeleton(en: str) -> str:
    """把英文句转成「首字母骨架」：功能词保留，实词只露首字母。

    例：One good way to study better is to help other people.
      → O__ g___ w__ to s____ b_____ is to h___ o____ p_____.
    用于翻译练习的第二层提示 —— 给结构抓手，但不给答案。
    """
    import re as _re
    out = []
    for p in _re.findall(r"[A-Za-z']+|[^A-Za-z']+", en or ""):
        if not _re.match(r"[A-Za-z]", p):
            out.append(p)
            continue
        if p.lower() in _FUNC_WORDS:
            out.append(p)
        else:
            out.append(p[0] + "_" * (len(p) - 1))
    return "".join(out)


def pick_session(db, mode: str, n: int = 5) -> dict:
    """取 n 句(学渣友好排序, 2026-10 重做):

    ① **不再混入错句**（2026-10 用户要求）：错句只进错题本，不占每日练习额度；
    ② 按"已学句数"进阶配难度: <100 → 3易+2中(不碰难, 保护信心), <300 → 2易+2中+1难, ≥300 → 1易+2中+2难;
    ③ 组内易→难(先热身建立手感, 再上挑战), 同档内固定搭配句优先(短语提分最快);
    ④ 同难度内随机抽样 —— 不再按 id 顺序, 避免同批相似句/同类短语扎堆。
    """
    sents = load_sentences()
    mode = "zh2en" if mode == "zh2en" else "en2zh"
    today = datetime.date.today().isoformat()
    # 错句不再置顶（只放在错题本里，用户想练自己进去练）
    picked, due_ids = [], set()
    # 新句(排除已出过的)
    done = db.translate_done_ids()
    todo = [s for s in sents if s.get("id") not in done]
    reuse = False
    if not todo and len(picked) < n:
        todo, reuse = [s for s in sents if s.get("id") not in due_ids], True
    # ---- 学渣友好: 难度进阶 + 语法进阶 + 组内易→难 + 同档打散 ----
    need = n - len(picked)
    mix = difficulty_mix(len(done))
    target = grammar_target(len(done))
    pool_all = todo
    by_lv = {lv: [s for s in pool_all if s.get("level", "easy") == lv] for lv in _LEVELS}
    chosen = []
    for lv, cnt in zip(_LEVELS, mix):
        pool = by_lv[lv]
        if cnt > 0 and pool:
            # 取"语法难度最接近当前目标"的一段, 段内随机打散(避免扎堆) ——
            # 目标分随已学量往上爬, 语法才真正由易到难推进
            random.shuffle(pool)
            pool.sort(key=lambda s: abs(grammar_rank(s) - target))
            head = pool[:max(cnt * 3, cnt)]
            chosen += random.sample(head, min(cnt, len(head)))
    if len(chosen) < need:      # 某档句库不够 → 用剩下的补(仍按难度+语法升序)
        used = {s["id"] for s in chosen}
        rest = [s for s in pool_all if s["id"] not in used]
        rest.sort(key=lambda s: (_LEVEL_ORDER.get(s.get("level", "easy"), 0), grammar_rank(s)))
        chosen += rest[:need - len(chosen)]
    # 兜底：保证每轮至少 1 句固定搭配（短语提分最快）。
    # 随机抽样下约 6% 的轮次会一句都没有，这里用同难度的短语句替换最末一句。
    if chosen and not any(s.get("phrase") for s in chosen):
        used = {s["id"] for s in chosen}
        ph_pool = [s for s in pool_all if s.get("phrase") and s["id"] not in used]
        if ph_pool:
            lv_last = chosen[-1].get("level", "easy")
            same = [s for s in ph_pool if s.get("level", "easy") == lv_last]
            chosen[-1] = random.choice(same or ph_pool)
    chosen.sort(key=lambda s: (_LEVEL_ORDER.get(s.get("level", "easy"), 0),
                               grammar_rank(s), 0 if s.get("phrase") else 1))
    picked += chosen
    out = []
    for s in picked:
        item = {"id": s["id"], "level": s.get("level", "easy"), "words": s.get("words", []),
                "phrase": s.get("phrase", ""), "review": s["id"] in due_ids,
                "tense": s.get("tense", ""), "grammar": s.get("grammar", ""),
                "point": s.get("point", ""),
                "phrase_cn": phrase_cn().get((s.get("phrase") or "").strip().lower(), "")}
        if mode == "en2zh":
            item["prompt"], item["hint"], item["skeleton"] = s["en"], "", ""
        else:
            # 汉译英：不再给「整句英文只挖一个空」（那是送答案）。
            # 只给语法点，另附「首字母骨架」供卡住时展开。
            item["prompt"] = s["zh"]
            item["hint"] = s.get("point", "")
            item["skeleton"] = _skeleton(s.get("en", ""))
        out.append(item)
    return {"mode": mode, "count": len(out), "sentences": out, "due_count": 0,
            "remaining": max(0, len(todo) - len(out)), "total": len(sents), "reuse": reuse,
            "mix": {"easy": mix[0], "mid": mix[1], "hard": mix[2]},
            "gate": target, "done_count": len(done),
            "grammar_ranks": [grammar_rank(s) for s in picked]}


def _parse(text: str):
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    v = d.get("verdict", "")
    if v not in ("correct", "partial", "wrong"):
        v = "partial"
    pts = []
    for p in (d.get("points") or []):
        if isinstance(p, dict) and p.get("point"):
            pts.append({"point": str(p["point"])[:80], "ok": bool(p.get("ok"))})
    ana = []
    for a in (d.get("analysis") or []):
        if isinstance(a, dict) and a.get("h") and a.get("b"):
            ana.append({"h": str(a["h"])[:24], "b": str(a["b"])[:240]})
    return {"verdict": v, "points": pts[:5], "analysis": ana[:5],
            "tense": str(d.get("tense", ""))[:30],
            "pattern": str(d.get("pattern", ""))[:40],
            "cause": str(d.get("cause", ""))[:12],
            "issues": str(d.get("issues", ""))[:150],
            "comment": str(d.get("comment", ""))[:150]}


def _prompt_en2zh(s: dict, answer: str) -> str:
    return (
        "你是浙江专升本英语翻译阅卷老师(英译汉), 严格按官方标准评分。\n"
        f"【英文原句】{s['en']}\n"
        f"【参考译文】{s['zh']}\n"
        f"【学生译文】{answer}\n\n"
        "评分步骤:\n"
        "1) 先提取原句 3-4 个关键信息点(谁/做了什么/时态/否定/关键搭配);\n"
        "2) 逐点核对学生的译文是否译出(ok: true/false);\n"
        "3) 判定档位: 意思完全忠实(措辞不同也认)→ correct; 有 1 处小瑕疵(漏译非关键词/用词欠准)→ partial; "
        "意思译错/漏关键点/语法崩 → wrong;\n"
        "4) 重要: 绝不因'表达不够地道'判错——意思对就算对;\n"
        "5) 给具体问题说明(错在哪, 40字内)、一句鼓励或建议(40字内)。\n"
        "6) 【详细解析】analysis: 3-4 条, 每条 {h:小标题, b:讲解(60字内, 大白话, 不堆术语)} —— 必须覆盖:"
        "① 句子结构/主干拆解 ② 关键语法点 ③ 翻译思路或技巧 ④ 易错点。\n"
        "7) 单独标出 【时态】tense(标准名称: 一般现在时/一般过去时/一般将来时/现在进行时/现在完成时/过去完成时 等) 和 "
        "【句型】pattern(如 主系表/主谓宾/主谓双宾/There be/强调句/祈使句 + 从句如 时间状语从句/定语从句/宾语从句)。\n"
        "8) 若判错(wrong/partial), 给错因标签 cause(只选一个: 时态/主谓一致/冠词/非谓语/漏译/搭配/语序/用词); 正确时留空。\n"
        '只输出 JSON: {"tense":"一般现在时","pattern":"主系表 + 时间状语",'
        '"points":[{"point":"要点","ok":true}],'
        '"verdict":"correct|partial|wrong","issues":"问题说明","comment":"鼓励/建议","cause":"时态",'
        '"analysis":[{"h":"句子结构","b":"..."}]}'
    )


def _prompt_zh2en(s: dict, answer: str) -> str:
    return (
        "你是浙江专升本英语翻译阅卷老师(汉译英), 严格按官方标准评分。\n"
        f"【中文原句】{s['zh']}\n"
        f"【参考译文】{s['en']}\n"
        f"【学生译文】{answer}\n\n"
        "评分步骤:\n"
        "1) 提取中文原句 3-4 个关键信息点(主语/动作/时态/关键搭配/否定);\n"
        "2) 逐点核对学生的英文译文: 意思是否译出 + 语法是否正确(时态/主谓一致/冠词/非谓语);\n"
        "3) 判定档位: 意思完整 + 语法基本正确(小错不碍理解)→ correct; 有 1 处语法错或漏译非关键点 → partial; "
        "意思错/重大语法错误/漏关键点 → wrong;\n"
        "4) 给具体问题说明(错在哪, 40字内)、正确写法或建议(40字内)。\n"
        "5) 【详细解析】analysis: 3-4 条, 每条 {h:小标题, b:讲解(60字内, 大白话)} —— 必须覆盖:"
        "① 中文原句的主干拆解 ② 关键语法点 ③ 英文表达思路/搭配 ④ 易错点。\n"
        "6) 单独标出 【时态】tense(标准名称) 和 【句型】pattern(如 主系表/主谓宾/There be/强调句/含时间状语从句)。\n"
        "7) 若判错, 给错因标签 cause(只选一个: 时态/主谓一致/冠词/非谓语/漏译/搭配/语序/用词); 正确时留空。\n"
        '只输出 JSON: {"tense":"一般现在时","pattern":"主系表",'
        '"points":[{"point":"要点","ok":true}],'
        '"verdict":"correct|partial|wrong","issues":"问题说明","comment":"鼓励/建议","cause":"时态",'
        '"analysis":[{"h":"句子结构","b":"..."}]}'
    )


def _schedule(db, sid: int, mode: str, result: dict, answer: str, today=None) -> None:
    """翻错 → 入错题本(明天重练); 重练翻对 → 升级间隔; 到顶 → 移出。"""
    today = today or datetime.date.today()
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    v = result.get("verdict")
    prev = db.translate_get(sid) or {}
    prev_step = int(prev.get("step") or 0)
    if v in ("wrong", "partial"):
        due = (today + datetime.timedelta(days=1)).isoformat()   # 打回第 1 级: 明天重练
        db.translate_mark(sid, mode, v, answer, ts, cause=result.get("cause", ""), due_date=due, step=0)
    elif prev.get("due_date"):
        step = prev_step + 1                                     # 重练翻对: 升一级
        if step >= len(db._TR_INTERVALS):
            db.translate_mark(sid, mode, v, answer, ts, cause="", due_date=None, step=step)   # 掌握, 移出
        else:
            due = (today + datetime.timedelta(days=db._TR_INTERVALS[step])).isoformat()
            db.translate_mark(sid, mode, v, answer, ts, cause="", due_date=due, step=step)
    else:
        db.translate_mark(sid, mode, v, answer, ts, cause="", due_date=None, step=0)   # 新句翻对: 仅记录


def check_translation(db, sid: int, mode: str, answer: str, today=None, log: bool = True) -> dict:
    """AI 判定一句翻译。返回判定 + 要点 + 解析 + 时态/句型 + 参考译文, 并按结果排期错句重练。
    log=False 时不写答题历史/不重排期(供老记录补解析用, 避免重复计数)。"""
    s = _find(sid)
    if not s:
        return {"error": "句子不存在"}
    mode = "zh2en" if mode == "zh2en" else "en2zh"
    answer = (answer or "").strip()
    if not answer:
        return {"error": "译文不能为空"}
    ref = s["en"] if mode == "zh2en" else s["zh"]
    prompt = _prompt_zh2en(s, answer) if mode == "zh2en" else _prompt_en2zh(s, answer)
    text = _chat(prompt)
    result = _parse(text)
    if not result:
        result = {"verdict": "unknown", "points": [], "analysis": [], "tense": "", "pattern": "",
                  "cause": "", "issues": "", "comment": "AI 暂时连不上, 请对照参考译文自评"}
    result["reference"] = ref
    result["source"] = "ai" if text else "offline"
    result["sid"] = sid
    if text and log:   # 只在 AI 判定成功且需记录时落库 + 排期 + 记答题历史(避免把离线态记为判定)
        _schedule(db, sid, mode, result, answer, today)
        db.translate_log_add(sid, mode, answer, result.get("verdict", ""),
                             result.get("cause", ""),
                             datetime.datetime.now().isoformat(timespec="seconds"),
                             analysis=json.dumps(result.get("analysis") or [], ensure_ascii=False),
                             tense=result.get("tense", ""), pattern=result.get("pattern", ""),
                             comment=result.get("comment", ""))
    return result


def _jlist(v) -> list:
    """解析 JSON 数组文本(容错, 非法则空数组)。"""
    if not v:
        return []
    try:
        d = json.loads(v)
        return d if isinstance(d, list) else []
    except Exception:
        return []


def fill_analysis(db, log_id: int) -> dict:
    """补生成某条历史记录的解析(老库无解析时现场判定并写回, 不新增记录/不改排期)。"""
    rec = db.translate_log_get(log_id)
    if not rec:
        return {"error": "记录不存在"}
    ana = _jlist(rec.get("analysis"))
    if ana:
        return {"analysis": ana, "tense": rec.get("tense", ""), "pattern": rec.get("pattern", ""),
                "comment": rec.get("comment", ""), "cached": True}
    r = check_translation(db, rec["sid"], rec["mode"], rec["answer"], log=False)
    if r.get("error"):
        return r
    a = r.get("analysis") or []
    db.translate_log_set_analysis(log_id, json.dumps(a, ensure_ascii=False),
                                  r.get("tense", ""), r.get("pattern", ""), r.get("comment", ""))
    return {"analysis": a, "tense": r.get("tense", ""), "pattern": r.get("pattern", ""),
            "comment": r.get("comment", ""), "reference": r.get("reference", ""), "cached": False}


def history(db, limit: int = 100) -> dict:
    """答题记录(每次作答一条, 倒序, 带原句/参考)。"""
    out = []
    for h in db.translate_log_list(limit):
        s = _find(h["sid"]) or {}
        md = h["mode"]
        out.append({"id": h["id"], "sid": h["sid"], "mode": md, "answer": h["answer"],
                    "verdict": h["verdict"], "cause": h.get("cause", ""), "ts": h["ts"],
                    "en": s.get("en", ""), "zh": s.get("zh", ""), "phrase": s.get("phrase", ""),
                    "level": s.get("level", ""),
                    "reference": (s.get("zh", "") if md == "en2zh" else s.get("en", "")),
                    "analysis": _jlist(h.get("analysis")), "tense": h.get("tense", ""),
                    "pattern": h.get("pattern", ""), "comment": h.get("comment", "")})
    st = db.translate_log_stats()
    st["mistakes"] = db.translate_stats().get("mistakes", 0)
    return {"count": st["total"], "items": out, "stats": st}


def mistakes(db) -> dict:
    """错题本: 待重练句(带原句/参考/错因/下次复习日)。"""
    out = []
    for m in db.translate_mistakes():
        s = _find(m["sid"])
        if not s:
            continue
        out.append({"sid": m["sid"], "mode": m["mode"], "verdict": m["verdict"],
                    "cause": m.get("cause", ""), "due_date": m.get("due_date", ""),
                    "step": m.get("step", 0), "en": s["en"], "zh": s["zh"],
                    "phrase": s.get("phrase", "")})
    return {"count": len(out), "items": out}


def stats(db) -> dict:
    return db.translate_stats()
