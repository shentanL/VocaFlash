# -*- coding: utf-8 -*-
"""一意多词训练数据构建(2026-09):
从中考 + 专升本的基础/核心词提取「同一中文义项对应多个英文词」的组。
组间按词数由少到多排序, 组内词按(长度, 真题频次)由简单到难排序。
"""
import json
import re

from app.db import VocabDB
from app.vocab_features import tier_of

POS = re.compile(r'^[a-z]+\.\s*')
REAL_POS = re.compile(r'(^|[；;])\s*(n|v|vt|vi|adj|adv|aux)\.', re.IGNORECASE)


def is_content_word(meaning: str) -> bool:
    """只保留实词(名词/动词/形容词/副词/情态动词), 排除纯虚词(prep/conj/pron/art)。"""
    return bool(REAL_POS.search(meaning or ''))


def senses(meaning: str) -> list[str]:
    """去词性前缀, 按分号/逗号拆义项, 去括号注释, 只要 ≥2 字中文义项。"""
    m = POS.sub('', meaning or '')
    parts = re.split(r'[；;，,]', m)
    out = []
    for p in parts:
        p = re.sub(r'[\[（(【].*?[\]）)】]', '', p).strip()
        p = p.strip('。 　、 ')
        if len(p) >= 2 and not re.match(r'^[A-Za-z]', p):
            out.append(p)
    return out


def build():
    db = VocabDB("vocabflash.db")
    groups = {}      # sense -> {word: freq}
    word_freq = {}   # word -> max exam_freq
    for key in ("zhongkao", "zhuanshengben"):
        did = db._deck_id(key)
        rows = db._query("SELECT word, meaning, exam_freq FROM words WHERE deck_id=?", (did,))
        for w, m, f in rows:
            if tier_of(w) not in ("basic", "core"):
                continue
            if not re.match(r'^[a-z]+\.', m or ''):
                continue
            if not is_content_word(m):
                continue   # 过滤纯虚词(优化: 只练实词同义词组)
            freq = int(f or 0)
            word_freq[w] = max(word_freq.get(w, 0), freq)
            for s in senses(m):
                g = groups.setdefault(s, {})
                g[w] = max(g.get(w, 0), freq)
    db.close()

    result = []
    for sense, wdict in groups.items():
        words = sorted(wdict.keys())
        if len(words) < 2 or len(words) > 10:
            continue
        # 组内由简单到难: 词长升序, 同长真题频次降序
        words.sort(key=lambda w: (len(w), -word_freq.get(w, 0)))
        result.append({"sense": sense, "words": words, "count": len(words),
                       "score": sum(word_freq.get(w, 0) for w in words)})

    # 按真题频次(组内词频次总和)降序 → 高频在前
    result.sort(key=lambda g: (-g["score"], g["count"], g["sense"]))
    # 切分 A/B/C: 高频辨析 ~300 / 常考搭配 ~500 / 低频认识 剩余
    for i, g in enumerate(result):
        if i < 300:
            g["cls"] = "A"
        elif i < 800:
            g["cls"] = "B"
        else:
            g["cls"] = "C"
    # 最终排序: A→B→C, 类内按词数由少到多
    order = {"A": 0, "B": 1, "C": 2}
    result.sort(key=lambda g: (order[g["cls"]], g["count"], g["sense"]))
    return result


if __name__ == "__main__":
    groups = build()
    out = {"groups": groups}
    with open("app/data/synonym_groups.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    # 统计
    from collections import Counter
    dist = Counter(g["count"] for g in groups)
    print("总组数:", len(groups))
    print("词数分布:", dict(sorted(dist.items())))
    print("前 5 组:")
    for g in groups[:5]:
        print(f"  [{g['count']}词] {g['sense']}: {g['words']}")
