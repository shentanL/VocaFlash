# -*- coding: utf-8 -*-
"""构建「多例句真实语境库」word_examples.json（不背单词式：每词 2-3 个真实例句）。"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.word_forms import lookup as forms_lookup

DATA = Path(__file__).resolve().parent.parent / "app" / "data"
OUT = DATA / "word_examples.json"

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
_BLANK = re.compile(r"_{2,}|_____")

def _sentences(text: str) -> list[str]:
    if not text:
        return []
    out = []
    for s in _SENT_SPLIT.split(str(text)):
        s = s.strip()
        if len(s) < 12 or _BLANK.search(s):
            continue
        if re.search(r"[A-Za-z]{3,}", s):
            out.append(s)
    return out

def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s[:220]

def _has_word(s: str, forms: set[str]) -> bool:
    low = s.lower()
    return any(re.search(r"(?<![a-z])" + re.escape(f) + r"(?![a-z])", low) for f in forms if f)

def main():
    vocab = {}
    for name in ("zhongkao", "zhuanshengben", "cet4"):
        d = json.loads((DATA / f"vocab_{name}.json").read_text(encoding="utf-8"))
        for w in d:
            key = w["word"].strip().lower()
            if not key:
                continue
            vocab.setdefault(key, []).append(w)

    exam_sentences: list[str] = []
    try:
        exams = json.loads((DATA / "exam_bank.json").read_text(encoding="utf-8"))
        for ex in exams:
            for sec in ex.get("sections", []):
                for s in _sentences(sec.get("passage", "")):
                    exam_sentences.append(s)
                for q in sec.get("questions", []):
                    for s in _sentences(q.get("question", "")):
                        exam_sentences.append(s)
    except Exception as e:
        print("exam load err", e)
    exam_sentences = list(dict.fromkeys(exam_sentences))
    print("exam sentences pool:", len(exam_sentences))

    dict_pool: list[tuple[str, str]] = []
    for entries in vocab.values():
        for w in entries:
            if w.get("example"):
                dict_pool.append((w["example"], w.get("example_cn", "")))
    dict_pool = list(dict.fromkeys(dict_pool))
    print("dict pool:", len(dict_pool))

    result = {}
    n_multi = 0
    for key, entries in vocab.items():
        w0 = entries[0]
        forms = {key}
        f = forms_lookup(w0["word"])
        if f and f.get("forms"):
            for x in f["forms"]:
                if x.get("form"):
                    forms.add(x["form"].strip().lower())
        forms = {x for x in forms if x and re.fullmatch(r"[a-z'\-]+", x)}

        exs = []
        seen = set()
        for w in entries:
            if w.get("example") and w["example"].strip() not in seen:
                seen.add(w["example"].strip())
                exs.append({"en": _clean(w["example"]), "cn": _clean(w.get("example_cn", "")), "src": "词典"})
                break
        for s in exam_sentences:
            if len(exs) >= 3:
                break
            if _has_word(s, forms) and s not in seen:
                seen.add(s)
                exs.append({"en": _clean(s), "cn": "", "src": "真题"})
        if len(exs) < 3:
            for e, cn in dict_pool:
                if len(exs) >= 3:
                    break
                if _has_word(e, forms) and e not in seen:
                    seen.add(e)
                    exs.append({"en": _clean(e), "cn": _clean(cn), "src": "词典"})
        if len(exs) >= 2:
            result[key] = exs[:3]
            n_multi += 1

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=0), encoding="utf-8")
    print("words with >=2 examples:", n_multi)
    print("output bytes:", OUT.stat().st_size)
    total_words = sum(len(v) for v in vocab.values())
    print("total vocab words:", total_words)
    from collections import Counter
    cnt = Counter(len(v) for v in result.values())
    print("example count distribution:", dict(sorted(cnt.items())))

if __name__ == "__main__":
    main()
