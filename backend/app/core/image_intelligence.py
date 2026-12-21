# -*- coding: utf-8 -*-
"""VocaFlash 词汇图像智能（2026-12）：分类、资格、查询构造、候选排序、提示词与许可。

设计目标：不是覆盖率 100%，而是每张显示图都对应词义；抽象/逻辑词允许纯文本。
所有函数都是纯函数（除 classify_all 显式写库），方便 CLI 和测试调用。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

# 分类：A 具体名词 / B 人物职业 / C 动作 / D 属性 / E 空间 / F 过程 / G 抽象 / H 逻辑语法 / I 习语 / J 多义
CATEGORY_LABELS = {
    "concrete_noun": "A·具体名词",
    "people_role": "B·人物职业",
    "action": "C·动作",
    "attribute": "D·属性形容词",
    "spatial_relation": "E·空间关系",
    "process": "F·过程变化",
    "abstract_concept": "G·抽象概念",
    "logical_grammar": "H·逻辑语法词",
    "idiom": "I·固定表达",
    "polysemy": "J·多义词",
}
ELIGIBILITY = ("high_visual_value", "conditional_visual_value",
               "low_visual_value", "not_suitable_for_imaging")
APPROVAL_STATES = ("candidate", "pending_review", "approved", "rejected", "needs_replacement")

LOGICAL_WORDS = {
    "although", "though", "however", "therefore", "unless", "despite", "because",
    "since", "while", "whereas", "whether", "if", "but", "and", "or", "so", "yet",
    "not", "no", "nor", "than", "that", "which", "who", "whom", "whose", "what",
    "when", "where", "why", "how", "this", "these", "those", "it", "they", "them",
    "he", "she", "his", "her", "we", "you", "i", "my", "your", "our", "their",
    "one", "two", "three", "first", "second", "the", "a", "an", "of", "for", "with",
    "by", "from", "to", "as", "at", "on", "in", "into", "about",
}
SPATIAL_WORDS = {"above", "below", "under", "over", "between", "behind", "beside",
                 "near", "next", "inside", "outside", "front", "back", "around",
                 "across", "through", "along", "against", "among", "beneath", "on",
                 "in", "at", "on", "onto", "off"}
PEOPLE_SUFFIXES = ("ist", "ian", "er", "or", "ee", "ant", "ent")
ABSTRACT_NOUN_SUFFIXES = ("tion", "sion", "ment", "ness", "ity", "ance", "ence",
                          "ship", "ism", "hood", "dom", "ure", "age", "cy", "al")
PEOPLE_WORDS = {"teacher", "student", "doctor", "nurse", "farmer", "worker",
                "driver", "cook", "chef", "police", "officer", "lawyer", "engineer",
                "artist", "dentist", "soldier", "manager", "boss", "clerk",
                "scientist", "writer", "singer", "actor", "player", "child", "baby",
                "man", "woman", "boy", "girl", "patient", "customer", "waiter",
                "waitress", "guide", "pilot", "sailor", "firefighter", "postman"}
ABSTRACT_NOUN_WORDS = {
    "justice", "freedom", "peace", "love", "hate", "hope", "faith", "trust",
    "courage", "honesty", "beauty", "truth", "wisdom", "knowledge", "health",
    "wealth", "success", "failure", "happiness", "sadness", "anger", "fear",
    "memory", "mind", "soul", "spirit", "culture", "society", "education",
    "information", "news", "advice", "progress", "change", "war", "law",
}
STATIVE_VERBS = {"be", "have", "do", "make", "get", "become", "seem", "look",
                 "feel", "think", "know", "believe", "want", "need", "mean",
                 "include", "involve", "consist", "depend", "contain", "belong",
                 "own", "exist", "remain", "appear", "agree", "disagree", "like",
                 "love", "hate", "prefer", "hope", "wish", "understand", "remember",
                 "forget", "realize", "consider", "suggest", "allow", "require",
                 "provide", "improve", "develop", "achieve", "compare", "decide"}
LEXICAL_VERBS = {"run", "jump", "swim", "eat", "drink", "walk", "drive", "read",
                 "write", "sing", "dance", "cook", "cut", "build", "throw", "catch",
                 "push", "pull", "open", "close", "climb", "carry", "wash", "clean",
                 "sleep", "laugh", "cry", "smile", "buy", "sell", "pay", "give",
                 "take", "put", "sit", "stand", "fly", "ride", "dig", "plant",
                 "paint", "draw", "play", "work", "study", "look", "listen", "speak"}
SENSE_HINTS = {
    "n.": ("名词", "concrete_noun"),
    "v.": ("动词", "action"),
    "adj.": ("形容词", "attribute"),
    "adv.": ("副词", "attribute"),
    "prep.": ("介词", "spatial_relation"),
    "conj.": ("连词", "logical_grammar"),
    "pron.": ("代词", "logical_grammar"),
    "num.": ("数词", "logical_grammar"),
    "art.": ("冠词", "logical_grammar"),
    "aux.": ("助动词", "logical_grammar"),
    "int.": ("感叹词", "logical_grammar"),
}


def _first_pos(meaning: str) -> str:
    first = (meaning or "").split("；")[0].split(";")[0].strip()
    for tag in SENSE_HINTS:
        if first.lower().startswith(tag):
            return tag
    # 释义里常见 "n. ...；v. ..."
    m = re.search(r"\b(n|v|adj|adv|prep|conj|pron|num|art|aux|int)\.", (meaning or "").lower())
    return (m.group(0) + ".") if m else ""


def classify_word(word: str, meaning: str = "") -> dict:
    """按拼写 + 中文释义前缀给出视觉分类与图像资格（可解释、可审核）。"""
    w = (word or "").strip().lower()
    m = meaning or ""
    pos = _first_pos(m)
    if not w:
        return {"category": "abstract_concept", "eligibility": "not_suitable_for_imaging",
                "pos": pos, "reason": "空词条"}
    if " " in w or "-" in w:
        return {"category": "idiom", "eligibility": "conditional_visual_value",
                "pos": pos, "reason": "多词/固定表达按整句意义配图"}
    if w in LOGICAL_WORDS or pos in ("conj.", "pron.", "num.", "art.", "aux.", "int."):
        return {"category": "logical_grammar", "eligibility": "not_suitable_for_imaging",
                "pos": pos, "reason": "逻辑/语法功能词，优先例句与结构提示"}
    if w in SPATIAL_WORDS or pos == "prep.":
        elig = "conditional_visual_value" if w in SPATIAL_WORDS else "low_visual_value"
        return {"category": "spatial_relation", "eligibility": elig,
                "pos": pos, "reason": "空间关系需要无歧义场景；抽象介词低价值"}
    if w in PEOPLE_WORDS or (pos == "n." and w.endswith(PEOPLE_SUFFIXES) and len(w) > 4):
        return {"category": "people_role", "eligibility": "high_visual_value",
                "pos": pos, "reason": "人物/职业可表演或代表"}
    if pos == "v." or (pos == "" and w.endswith("ing") and len(w) > 5):
        if w in STATIVE_VERBS and w not in LEXICAL_VERBS:
            return {"category": "abstract_concept", "eligibility": "low_visual_value",
                    "pos": pos or "v.", "reason": "状态/抽象动词，单图易误导"}
        return {"category": "action", "eligibility": "high_visual_value",
                "pos": pos or "v.", "reason": "动作动词可用清晰场景表示"}
    if pos == "adj." or pos == "adv.":
        if w in ("good", "bad", "important", "necessary", "possible", "able",
                 "available", "various", "main", "major", "basic", "general"):
            return {"category": "abstract_concept", "eligibility": "low_visual_value",
                    "pos": pos, "reason": "抽象属性难以用单张图准确表达"}
        return {"category": "attribute", "eligibility": "conditional_visual_value",
                "pos": pos, "reason": "属性形容词适合对比/示例图"}
    if pos == "n." or pos == "":
        if w in ("time", "life", "way", "thing", "people", "world", "part",
                 "place", "case", "point", "fact", "idea", "problem", "reason",
                 "result", "change", "chance", "effect", "power", "right", "truth") or w in ABSTRACT_NOUN_WORDS:
            return {"category": "abstract_concept", "eligibility": "low_visual_value",
                    "pos": pos or "n.", "reason": "抽象名词，概念图需谨慎"}
        if any(w.endswith(s) and len(w) > len(s) + 2 for s in ABSTRACT_NOUN_SUFFIXES) and w not in (
                "picture", "nature", "adventure", "temperature", "vegetable", "furniture",
                "structure", "creature", "feature", "culture", "mixture", "measure",
                "pleasure", "treasure", "courage", "language", "message", "passage",
                "village", "college", "bridge", "orange", "fridge", "cage", "page"):
            return {"category": "abstract_concept", "eligibility": "conditional_visual_value",
                    "pos": pos or "n.", "reason": "抽象名词后缀，需场景化概念图"}
        return {"category": "concrete_noun", "eligibility": "high_visual_value",
                "pos": pos or "n.", "reason": "具体名词，照片/插图最有效"}
    return {"category": "abstract_concept", "eligibility": "conditional_visual_value",
            "pos": pos, "reason": "默认条件价值，需人工复核"}


def classify_all(db, apply: bool = True) -> dict:
    """批量分类并写回 words.image_category / image_eligibility / image_pos。"""
    rows = db._query("SELECT id, word, meaning FROM words")
    counts = {}
    out = []
    for wid, word, meaning in rows:
        c = classify_word(word or "", meaning or "")
        out.append((wid, c))
        key = (c["eligibility"], c["category"])
        counts[key] = counts.get(key, 0) + 1
    if apply:
        for wid, c in out:
            db._execute(
                "UPDATE words SET image_category=?, image_eligibility=?,"
                " image_pos=? WHERE id=?",
                (c["category"], c["eligibility"], c["pos"], wid))
        db._commit()
    return {"total": len(rows),
            "eligibility": {e: sum(1 for _, c in out if c["eligibility"] == e)
                            for e in ELIGIBILITY},
            "category": {cat: sum(1 for _, c in out if c["category"] == cat)
                         for cat in CATEGORY_LABELS},
            "by_combo": {f"{e}/{c}": n for (e, c), n in counts.items()}}


def build_search_queries(word: str, meaning: str = "", category: str = "") -> list[str]:
    """生成 sense-aware 搜索短语；不把裸单词作为唯一查询。"""
    w = (word or "").strip()
    if not w:
        return []
    zh = re.split(r"[；;]", (meaning or "").strip())[0]
    zh = re.sub(r"^(n|v|adj|adv|prep|conj|pron|num|art|aux|int)\.\s*", "", zh, flags=re.I).strip()
    scene = {
        "concrete_noun": "object close up photo",
        "people_role": "person doing job photo",
        "action": "action demonstration photo",
        "attribute": "example comparison photo",
        "spatial_relation": "clear spatial position diagram",
        "abstract_concept": "concept illustration simple",
        "logical_grammar": "text only",
    }.get(category, "clear photo")
    qs = [f"{w} {scene}".strip()]
    if zh:
        qs.append(f"{w} {zh} {scene}".strip())
    qs.append(f"{w} meaning visual example")
    seen = []
    for q in qs:
        if q and q.lower() not in [x.lower() for x in seen] and q.lower() != w.lower():
            seen.append(q)
    return seen[:3]


def generation_prompt(word: str, meaning: str = "", category: str = "") -> str:
    """AI 配图提示词政策：不含目标词/中文标签/水印/多焦点。"""
    zh = re.split(r"[；;]", (meaning or "").strip())[0]
    zh = re.sub(r"^(n|v|adj|adv|prep|conj|pron|num|art|aux|int)\.\s*", "", zh, flags=re.I).strip()
    style = {
        "concrete_noun": "clean realistic photograph, single clear object, plain background",
        "people_role": "natural photograph of one person clearly performing the role",
        "action": "clear action photograph showing the movement unambiguously",
        "attribute": "simple side-by-side comparison illustrating the quality",
        "spatial_relation": "minimal diagram with two distinct objects showing the spatial relation",
        "abstract_concept": "simple educational conceptual illustration with one clear idea",
    }.get(category, "simple educational illustration, one clear visual focus")
    return (f"Create one vocabulary flashcard illustration for the meaning: {zh or word}. "
            f"Visual category: {category or 'general'}. Scene: {style}. "
            "Square 1:1, simple composition, no text, no letters, no words, no watermark, "
            "no labels, no target word or translation written in the image.")


def rank_candidates(word: str, meaning: str, candidates: list[dict]) -> list[dict]:
    """候选排序（可解释评分，不宣称语义绝对正确）：tags 命中 + 来源 + 分辨率。"""
    w = (word or "").strip().lower()
    m = (meaning or "").strip().lower()
    w_tokens = {x for x in re.findall(r"[a-z]+", w) if len(x) > 1}
    z_tokens = {x for x in re.findall(r"[\u4e00-\u9fff]{2,}", m)}
    out = []
    for i, c in enumerate(candidates or []):
        tags = str(c.get("tags") or c.get("image_tags") or "").lower()
        tag_tokens = set(re.findall(r"[a-z]+", tags))
        score = 0.0
        semantic = 0.0
        if w_tokens and (w_tokens & tag_tokens):
            semantic += 30
        if any(t in tags for t in w_tokens):
            semantic += 10
        if z_tokens and any(t in tags for t in z_tokens):
            semantic += 10
        score += min(40.0, semantic)
        src = str(c.get("source") or c.get("image_source") or "").lower()
        if src.startswith("pixabay"):
            score += 20
        elif src == "wikimedia":
            score += 15
        elif src == "ai":
            score += 10
        try:
            width = int(c.get("width") or c.get("image_width") or 0)
            height = int(c.get("height") or c.get("image_height") or 0)
        except (TypeError, ValueError):
            width = height = 0
        if width >= 640 and height >= 480:
            score += 20
        elif width >= 320 and height >= 240:
            score += 12
        elif width > 0 and height > 0:
            score += 5
        if c.get("duplicate") or c.get("is_duplicate"):
            score -= 40
        out.append({**c, "score": round(max(0.0, min(100.0, score)), 2),
                    "rank_reason": {"semantic": min(40, semantic), "source": src,
                                    "resolution": [width, height]}})
        out[-1]["_i"] = i
    out.sort(key=lambda x: (-x["score"], x["_i"]))
    for x in out:
        x.pop("_i", None)
    return out


VALIDATION_VERSION = "image-final-v1"


def license_for_source(source: str) -> str:
    s = (source or "").lower()
    if s.startswith("pixabay"):
        return "Pixabay Content License"
    if s == "ai":
        # 不能把生成服务条款等同于 project-owned；许可未单独核实时不作为生产图
        return "AI generated (CogView-3-Flash) — generation terms not verified"
    if s == "wikimedia":
        return "Wikimedia Commons (license must be verified per file)"
    return ""


def license_status_for_source(source: str) -> str:
    s = (source or "").lower()
    if s.startswith("pixabay"):
        return "provider_license_known"
    if s == "ai":
        return "unverified_generation_terms"
    if s == "wikimedia":
        return "unverified_per_file"
    return "unknown_source"


def finalize_record(row: dict) -> dict:
    """对单条图像记录给出最终生产决定（确定性规则，不调用外部付费服务）。

    row 至少含：image_url, image_source, image_manual, image_audit, image_audit2,
    image_audit3, image_category, image_eligibility, image_width, image_height。
    返回 status/reason/license_status；不确定的一律不显示（pending_review/rejected）。
    """
    src = (row.get("image_source") or "").lower()
    if not (row.get("image_url") or "").strip():
        return {"status": "", "reason": "text_only_no_image", "license_status": ""}
    if row.get("image_manual") == 0:
        return {"status": "rejected", "reason": "manual_reject", "license_status": license_status_for_source(src)}
    elig = row.get("image_eligibility") or ""
    if elig == "not_suitable_for_imaging":
        return {"status": "rejected", "reason": "visual_eligibility_not_suitable",
                "license_status": license_status_for_source(src)}
    w, h = int(row.get("image_width") or 0), int(row.get("image_height") or 0)
    if w and h and (w < 200 or h < 150):
        return {"status": "needs_replacement", "reason": "resolution_too_small",
                "license_status": license_status_for_source(src)}
    if not (row.get("image_sha256") or ""):
        return {"status": "needs_replacement", "reason": "missing_file_or_hash",
                "license_status": license_status_for_source(src)}
    # 语义证据：严格通过 / 严格拒绝后的宽松复核通过 / 人工通过
    if row.get("image_manual") == 1:
        sem = ("approved", "manual_approval")
    elif row.get("image_audit") == 1:
        sem = ("approved", "legacy_model_strict_audit")
    elif row.get("image_audit2") == 1:
        sem = ("approved", "legacy_model_loose_recheck")
    elif row.get("image_audit3") == 1:
        sem = ("pending_review", "lenient_only_needs_human")
    else:
        sem = ("pending_review", "no_semantic_evidence")
    # 许可证据：Pixabay 来源许可明确；AI/Wikimedia/未知来源不自动放行
    lic_status = license_status_for_source(src)
    if sem[0] != "approved":
        return {"status": sem[0], "reason": sem[1], "license_status": lic_status}
    if lic_status != "provider_license_known":
        return {"status": "pending_review", "reason": "license_unverified:" + lic_status,
                "license_status": lic_status}
    return {"status": "approved", "reason": sem[1] + "|" + lic_status,
            "license_status": lic_status}


def finalize_collection(db, apply: bool = True) -> dict:
    """全量最终校验（幂等）：所有有图词条都写入状态/原因/许可状态/版本。"""
    rows = db._query(
        "SELECT id, word, image_url, image_source, image_manual, image_audit,"
        " image_audit2, image_audit3, image_category, image_eligibility,"
        " image_width, image_height, image_sha256 FROM words"
        " WHERE COALESCE(image_url,'')<>''")
    counts = {}
    out = []
    for r in rows:
        d = {"id": r[0], "word": r[1], "image_url": r[2], "image_source": r[3],
             "image_manual": r[4], "image_audit": r[5], "image_audit2": r[6],
             "image_audit3": r[7], "image_category": r[8], "image_eligibility": r[9],
             "image_width": r[10], "image_height": r[11], "image_sha256": r[12]}
        res = finalize_record(d)
        out.append((res, d))
        counts[res["status"]] = counts.get(res["status"], 0) + 1
    if apply:
        for res, d in out:
            db._execute(
                "UPDATE words SET image_status=?, image_validation_version=?,"
                " image_validation_reason=?, image_license_status=?,"
                " image_license=CASE WHEN ?='' THEN image_license ELSE ? END"
                " WHERE id=?",
                (res["status"], VALIDATION_VERSION, res["reason"], res["license_status"],
                 license_for_source(d["image_source"]), license_for_source(d["image_source"]), d["id"]))
        db._commit()
    return {"total": len(rows), "counts": counts}


def file_metadata(path: str | Path) -> dict:
    """sha256 + 尺寸 + 8x8 均值哈希（感知重复粗筛）。"""
    p = Path(path)
    raw = p.read_bytes()
    meta = {"sha256": hashlib.sha256(raw).hexdigest(), "width": 0, "height": 0,
            "phash": ""}
    try:
        from PIL import Image
        with Image.open(p) as im:
            meta["width"], meta["height"] = im.size
            g = im.convert("L").resize((8, 8))
            # Pillow 14 移除 getdata()，优先使用新版 get_flattened_data()
            px = list(g.get_flattened_data()) if hasattr(g, "get_flattened_data") else list(g.getdata())
            avg = sum(px) / len(px)
            bits = "".join("1" if v >= avg else "0" for v in px)
            meta["phash"] = "%016x" % int(bits, 2)
    except Exception:
        pass
    return meta
