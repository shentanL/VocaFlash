# -*- coding: utf-8 -*-
"""统一生词提取管线（V2.2）。

唯一负责回答两个问题：一个 token 是什么词（canonical lemma），以及它是否已学。
``word_tools`` 保留原有公开函数名作为薄封装；本模块不写数据库。

设计稿：D:\\GALGAME\\WORD-EXTRACTION-SOLUTION.md
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from .word_tools import STOPWORDS, irregulars, rule_candidates

MAX_TEXTS = 5000
MAX_CHARS = 4_000_000

_ZW = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad"))
_CONTR_IRREG = {"can't": "can", "won't": "will", "shan't": "shall", "ain't": "be"}
_CONTR_SFX = ("n't", "'re", "'ve", "'ll", "'d", "'m", "'s")
_TOK = re.compile(r"[A-Za-z]+(?:['\-][A-Za-z]+)*'?")


def normalise(text: str) -> str:
    """NFKC、去零宽/软连字符、弯引号转直、破折号转 '-'、合并 PDF 断行连字符。"""
    if not text:
        return ""
    t = unicodedata.normalize("NFKC", str(text)).translate(_ZW)
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u02bc", "'")
    t = re.sub(r"[\u2010\u2011\u2012\u2013]", "-", t)
    t = re.sub(r"(?<=[A-Za-z])-\s*\n\s*(?=[a-z])", "", t)
    return t


@dataclass(frozen=True)
class Token:
    key: str
    pos: int
    text_idx: int
    cap: bool
    sent_initial: bool
    allcaps: bool
    reason: str = ""


def tokenize(text: str, text_idx: int = 0, base_pos: int = 0,
             whole_lib: frozenset | set = frozenset()) -> list[Token]:
    """S0+S1：规范化并分词。每个被排除的 token 都带 reason，绝不静默丢弃。"""
    out: list[Token] = []
    t = normalise(text)
    for m in _TOK.finditer(t):
        raw = m.group(0).rstrip("'")
        if not raw:
            continue
        low = raw.lower()
        j = m.start() - 1
        while j >= 0 and t[j] in " \t\r":
            j -= 1
        sent_init = j < 0 or t[j] in ".!?:;\n\"("
        cap = raw[0].isupper()
        allc = len(raw) > 1 and raw.isupper()
        pos = base_pos + m.start()

        def mk(k: str, reason: str = "") -> Token:
            return Token(k, pos, text_idx, cap, sent_init, allc, reason)

        if low in whole_lib:                      # 词库内的 e-mail / o'clock 整体保留
            out.append(mk(low))
            continue
        if low in _CONTR_IRREG:
            out.append(mk(_CONTR_IRREG[low], "contraction"))
            continue
        done = False
        for s in _CONTR_SFX:
            if low.endswith(s) and len(low) > len(s):
                stem = low[: -len(s)]
                out.append(mk(stem, "contraction" if (s != "'s" or stem in STOPWORDS) else ""))
                done = True
                break
        if done:
            continue
        if low.endswith("s'"):
            low = low[:-1]
        if "-" in low:                             # 复合词拆分，不整词丢弃
            for part in low.split("-"):
                if part:
                    out.append(mk(part))
            continue
        out.append(mk(low))
    return out


def tokenize_simple(text: str, lexicon: set | None = None) -> list[str]:
    """兼容旧 ``tokenize`` 的 list[str] 形态（不返回 reason / 位置）。"""
    whole = frozenset(k for k in (lexicon or set()) if "-" in k or "'" in k)
    keys = [t.key for t in tokenize(text, whole_lib=whole) if not t.reason]
    return [k for k in keys
            if len(k) >= 3 and k not in STOPWORDS
            and k.replace("-", "").replace("'", "").isalpha()]


@dataclass(frozen=True)
class Res:
    lemma: str
    alts: tuple = ()
    how: str = "self"


class Resolver:
    """仅屈折还原；每个候选必须在词库中（由 lexicon 验证），不用派生词族。"""

    def __init__(self, lexicon: set):
        self.lex = lexicon
        self._memo: dict[str, Res] = {}

    def resolve(self, form: str) -> Res:
        w = (form or "").strip().lower()
        r = self._memo.get(w)
        if r is None:
            r = self._memo[w] = self._resolve(w)
        return r

    def _resolve(self, w: str) -> Res:
        if not w:
            return Res(w, (), "oov")
        cands: list[tuple[str, str]] = []
        for c in irregulars().get(w, []):
            if c in self.lex and c != w:
                cands.append((c, "irregular"))
        for c in rule_candidates(w):
            if c in self.lex and c != w and all(c != x for x, _ in cands):
                cands.append((c, "rule"))
        if w in self.lex:                          # 词库词条优先代表自己
            return Res(w, tuple(c for c, _ in cands), "library")
        if cands:
            return Res(cands[0][0], tuple(c for c, _ in cands[1:]), cands[0][1])
        return Res(w, (), "oov")


class KnownIndex:
    """唯一“已学”判定：learned surface → 同一 Resolver 规范化一次。"""

    def __init__(self, learned_surface, resolver: Resolver):
        self.res = resolver
        self.known: set[str] = set()
        for s in learned_surface:
            s = (s or "").strip().lower()
            if not s:
                continue
            self.known.add(resolver.resolve(s).lemma)
            self.known.add(s)

    def is_known(self, r: Res, surface: str) -> bool:
        if r.lemma in self.known or surface in self.known:
            return True
        # 词库词条只为自身状态负责；非词条屈折才用已验证词干判已学
        return r.how != "library" and any(a in self.known for a in r.alts)


def load_lexicon(db) -> dict[str, list[int]]:
    lex: dict[str, list[int]] = {}
    for wid, w in db._query("SELECT id, word FROM words ORDER BY id"):
        key = (w or "").strip().lower()
        if key:
            lex.setdefault(key, []).append(wid)
    return lex


def load_learned(db) -> set[str]:
    """fail closed：读不到已学状态必须抛错，不能假装“什么都没学”。"""
    learned = {(w or "").strip().lower() for (w,) in db._query(
        "SELECT w.word FROM review_state r JOIN words w ON w.id=r.word_id")}
    learned |= {(w or "").strip().lower() for (w,) in db._query("SELECT word FROM vocab_notes")}
    learned |= {(w or "").strip().lower() for (w,) in db._query(
        "SELECT word_key FROM learning_pins")}
    learned.discard("")
    return learned


def build_context(db):
    lex = load_lexicon(db)
    resolver = Resolver(set(lex))
    known = KnownIndex(load_learned(db), resolver)
    return lex, resolver, known


def extract(db, texts, learned_extra=None, limit: int = 30) -> dict:
    """S0–S8；返回 {words,total_candidates,truncated,truncated_input,skipped}。只读。"""
    lex, resolver, kidx = build_context(db)
    if learned_extra:
        extra = KnownIndex({(x or "").strip().lower() for x in learned_extra}, resolver)
        kidx.known |= extra.known
    whole_lib = frozenset(k for k in lex if "-" in k or "'" in k)

    diag: Counter = Counter()
    if texts is None:
        texts = []
    if not isinstance(texts, (list, tuple)):
        texts = [texts]
    clean = [t for t in texts if isinstance(t, str)]
    truncated_input = len(clean) != len(texts)
    if len(clean) > MAX_TEXTS:
        clean, truncated_input = clean[:MAX_TEXTS], True

    toks: list[Token] = []
    budget, base = MAX_CHARS, 0
    for i, t in enumerate(clean):
        if budget <= 0:
            truncated_input = True
            break
        t = t[:budget]
        budget -= len(t)
        toks.extend(tokenize(t, i, base, whole_lib))
        base += len(t) + 1

    lower_seen = {t.key for t in toks if not t.cap}
    forms_in_doc = {t.key for t in toks}
    agg: dict[str, dict] = {}
    for tk in toks:
        k = tk.key
        if tk.reason:
            diag[tk.reason] += 1
            continue
        if len(k) < 3 or k in STOPWORDS or not k.replace("-", "").replace("'", "").isalpha():
            diag["stopword_or_short"] += 1
            continue
        r = resolver.resolve(k)
        if r.how == "oov":                     # 仅同文共现可验证的合并
            for c in rule_candidates(k):
                if c in forms_in_doc and c != k:
                    r = Res(c, (), "cooccur")
                    break
        in_lib = r.lemma in lex
        if not in_lib:
            if tk.allcaps and len(k) <= 6:
                diag["abbreviation"] += 1
                continue
            if tk.cap and not tk.sent_initial and k not in lower_seen:
                diag["proper_noun"] += 1
                continue
        if r.lemma in STOPWORDS:
            diag["stopword_or_short"] += 1
            continue
        if kidx.is_known(r, k):
            diag["known"] += 1
            continue
        e = agg.get(r.lemma)
        if e is None:
            e = agg[r.lemma] = {"count": 0, "first": tk.pos, "docs": set(),
                                "forms": Counter(), "in_library": in_lib}
        e["count"] += 1
        e["docs"].add(tk.text_idx)
        e["forms"][k] += 1

    ranked = sorted(agg.items(), key=lambda kv: (-kv[1]["count"], kv[1]["first"], kv[0]))
    lim = max(1, min(int(limit or 30), 10 ** 6))
    words = []
    for lemma, e in ranked[:lim]:
        words.append({
            "word": lemma, "count": e["count"], "in_library": e["in_library"],
            "forms": dict(e["forms"]), "doc_count": len(e["docs"]),
        })
    return {"words": words, "total_candidates": len(ranked), "truncated": len(ranked) > lim,
            "truncated_input": truncated_input, "skipped": dict(diag)}
