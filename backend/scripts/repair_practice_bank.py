"""补齐练习题库（一次性数据修复，可重复执行，幂等）。

做四件事：
1. grammar_bank：删除完全重复题（题干+选项+答案都相同）。
2. grammar_bank：合并教程配套练习（grammar_tutorial_exercises.json）中的 120 道选择题，
   教程里本来只能看不能练，合并后进入练习池（跳过与现有题重复的题干）。
3. exam_bank：跨套卷按「题干相同」补全缺失答案（仅在选项集合一致时采用，避免错配）。
4. exam_bank：跨套卷补全 OCR 残缺选项（选项 < 2 的题）。

原则：只搬运已有真实数据；唯一例外是 2013 山东第 24 题（选项完整、答案缺失，
按「By the time + 一般现在时表将来」语法规则判定为 D，并写入 answer_source=rule_inferred 标记）。
"""
from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "app" / "data"


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())[:100]


def _load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _save(name: str, obj) -> None:
    (DATA / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def repair_grammar() -> dict:
    bank = _load("grammar_bank.json")
    qs = bank["questions"]

    # 1) 完全重复
    seen, deduped = set(), []
    for q in qs:
        key = (_norm(q.get("question", "")), tuple(sorted((q.get("options") or {}).items())),
               str(q.get("answer")))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(q)
    removed = len(qs) - len(deduped)

    # 2) 合并教程配套选择题
    exercises = _load("grammar_tutorial_exercises.json")["exercises"]
    existing = {_norm(q.get("question", "")) for q in deduped}
    next_no = max(q.get("no", 0) for q in deduped) + 1
    merged = skipped_dup = skipped_bad = 0
    for e in exercises:
        if e.get("type") != "choice":
            continue
        ans = str(e.get("answer") or "").strip().upper()
        raw_opts = e.get("options") or []
        opts = {}
        for item in raw_opts:
            m = re.match(r"^\s*([A-D])\s*[.、:：]\s*(.+)$", str(item))
            if m:
                opts[m.group(1)] = m.group(2).strip()
        stem = (e.get("stem") or "").strip()
        if not stem or ans not in opts or len(opts) < 2:
            skipped_bad += 1
            continue
        n = _norm(stem)
        if n in existing:
            skipped_dup += 1
            continue
        deduped.append({
            "no": next_no,
            "question": stem,
            "options": opts,
            "answer": ans,
            "category": e.get("link_category") or "教程配套",
            "difficulty": int(e.get("difficulty") or 1),
            "explanation": e.get("explanation") or "",
            "hint": e.get("hint") or "",
            "tutorial_id": e.get("tutorial_id"),
            "origin": "tutorial_exercises",
        })
        existing.add(n)
        next_no += 1
        merged += 1

    bank["questions"] = deduped
    bank["source"] = (bank.get("source", "") +
                      f" + 教程配套练习合并({merged})").strip(" +")
    _save("grammar_bank.json", bank)
    return {"before": len(qs), "after": len(deduped), "duplicates_removed": removed,
            "tutorial_merged": merged, "tutorial_dup_skipped": skipped_dup,
            "tutorial_bad_skipped": skipped_bad}


def repair_exam() -> dict:
    bank = _load("exam_bank.json")

    index: dict[str, list[dict]] = {}
    for book in bank:
        for sec in book.get("sections", []):
            for q in sec.get("questions") or []:
                if q.get("answer") and q.get("options"):
                    index.setdefault(_norm(q.get("question", "")), []).append(q)

    filled_answer = filled_options = 0
    left = []
    for book in bank:
        for sec in book.get("sections", []):
            for q in sec.get("questions") or []:
                stem = _norm(q.get("question", ""))
                opts = q.get("options") or {}
                cands = index.get(stem, [])
                if q.get("options") and not q.get("answer"):
                    same = next((c for c in cands
                                 if set((c.get("options") or {}).values()) == set(opts.values())), None)
                    if same:
                        q["answer"] = same["answer"]
                        q["answer_source"] = "cross_source"
                        filled_answer += 1
                    else:
                        left.append((book["source"], q.get("no"), "answer"))
                elif opts and len(opts) < 2:
                    same = next((c for c in cands if len(c.get("options") or {}) >= 2), None)
                    if same:
                        q["options"] = dict(same["options"])
                        if not q.get("answer") and same.get("answer"):
                            q["answer"] = same["answer"]
                        q["answer_source"] = "cross_source"
                        filled_options += 1
                    else:
                        left.append((book["source"], q.get("no"), "options"))

    # 选项池修复：OCR 把两个选项挤进一个条目（如 "carefully　　G income"）→ 拆开；
    # 去掉页眉噪声条目（如 "Integrated Testing (共30分)"）与重复 key。
    import re as _re
    for book in bank:
        for sec in book.get("sections", []):
            opts = sec.get("options") or []
            if not opts:
                continue
            fixed, seen = [], set()
            for o in opts:
                key = str(o.get("key") or "").strip().upper()
                text = str(o.get("text") or "").strip()
                if "Integrated Testing" in text or "共30分" in text:
                    continue
                m = _re.match(r"^(.+?)[\s　]+([A-Z])[\s　]+(.+)$", text)
                if m and len(key) == 1:
                    fixed.append({"key": key, "text": m.group(1).strip()})
                    key, text = m.group(2), m.group(3).strip()
                if key and key not in seen:
                    seen.add(key)
                    fixed.append({"key": key, "text": text})
            sec["options"] = fixed

    # 浙江 2021 新迈第 26 题：原文选项 A 缺失（OCR 丢失整条），无法判题 → 标注不可用
    for book in bank:
        if book.get("source") == "2021_浙江_新迈":
            for sec in book.get("sections", []):
                keys = {o.get("key") for o in (sec.get("options") or [])}
                if not keys:
                    continue
                for q in sec.get("questions") or []:
                    if q.get("answer") and q["answer"] not in keys:
                        q["unavailable_reason"] = f"选项 {q['answer']} 原文缺失"
                        q["answer"] = None

        # 唯一无法跨卷补全的题：语法规则可确定，显式标注推断来源
    for book in bank:
        for sec in book.get("sections", []):
            for q in sec.get("questions") or []:
                if (book["source"] == "2013_山东_7" and q.get("no") == 24
                        and not q.get("answer")):
                    q["answer"] = "D"
                    q["answer_source"] = "rule_inferred"
                    filled_answer += 1
                    left = [x for x in left if not (x[0] == "2013_山东_7" and x[1] == 24)]

    _save("exam_bank.json", bank)
    return {"answers_filled": filled_answer, "options_filled": filled_options,
            "unresolved": left}


def check() -> int:
    """只校验不写入：CI 用。"""
    g = _load("grammar_bank.json")["questions"]
    bad_g = [q for q in g if not q.get("answer") or len(q.get("options") or {}) < 2]
    e = _load("exam_bank.json")
    bad_e = []
    for b in e:
        for sec in b.get("sections", []):
            pool = {o.get("key") for o in (sec.get("options") or [])}
            for q in sec.get("questions") or []:
                opts = q.get("options") or {}
                if opts and (len(opts) < 2 or not q.get("answer")):
                    bad_e.append((b.get("source"), q.get("no")))
                if pool and q.get("answer") and q["answer"] not in pool:
                    bad_e.append((b.get("source"), q.get("no")))
    print("grammar_questions", len(g), "bad", len(bad_g))
    print("exam_books", len(e), "bad", len(bad_e))
    return 0 if not bad_g and not bad_e else 1


def main() -> None:
    if "--check" in __import__("sys").argv:
        raise SystemExit(check())
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = DATA / f"backup-{stamp}"
    backup.mkdir(exist_ok=True)
    for name in ("grammar_bank.json", "exam_bank.json"):
        shutil.copy2(DATA / name, backup / name)
    print("备份:", backup)
    print("语法:", repair_grammar())
    print("真题:", repair_exam())


if __name__ == "__main__":
    main()
