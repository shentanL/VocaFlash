# -*- coding: utf-8 -*-
"""名词单复数变形生成(2026-09): 给可数(C)/均可(B)名词生成复数形式。
规则复数 + 内置不规则/单复同形/外来词复数词表 → app/data/word_plurals.json
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "vocabflash.db"
COUNT = BASE / "app" / "data" / "word_countability.json"
OUT = BASE / "app" / "data" / "word_plurals.json"

# 不规则复数 / 单复同形 / 外来词复数(权威词典常用)
IRREGULAR = {
    "child": "children", "man": "men", "woman": "women", "foot": "feet",
    "tooth": "teeth", "mouse": "mice", "goose": "geese", "ox": "oxen",
    "person": "people", "louse": "lice", "die": "dice",
    "crisis": "crises", "analysis": "analyses", "thesis": "theses",
    "basis": "bases", "diagnosis": "diagnoses", "hypothesis": "hypotheses",
    "oasis": "oases", "parenthesis": "parentheses", "synthesis": "syntheses",
    "phenomenon": "phenomena", "criterion": "criteria", "datum": "data",
    "medium": "media", "bacterium": "bacteria", "curriculum": "curricula",
    "memorandum": "memoranda", "stratum": "strata", "spectrum": "spectra",
    "nucleus": "nuclei", "syllabus": "syllabi", "focus": "foci",
    "cactus": "cacti", "fungus": "fungi", "alumnus": "alumni",
    "stimulus": "stimuli", "corpus": "corpora", "genus": "genera",
    "axis": "axes", "index": "indices", "appendix": "appendices",
    "matrix": "matrices", "vertex": "vertices", "apex": "apices",
    "formula": "formulas", "antenna": "antennae", "larva": "larvae",
    "nebula": "nebulae", "alga": "algae", "crisis": "crises",
}
SAME = {"sheep", "deer", "fish", "series", "species", "aircraft", "offspring",
        "means", "works", "headquarters", "crossroads", "spacecraft",
        "swine", "salmon", "trout", "cod", "bison", "moose", "hovercraft"}
PLURAL_ONLY = {"scissors", "glasses", "trousers", "jeans", "shorts", "pants",
               "clothes", "goods", "stairs", "savings", "belongings", "remains",
               "thanks", "congratulations", "surroundings", "earnings", "wages",
               "police", "people", "cattle", "poultry", "vermin", "premises",
               "headquarters", "shorts", "tights", "binoculars", "pliers"}

# f/fe -> ves 的常用词
F_VES = {"leaf", "knife", "wife", "life", "wolf", "half", "loaf", "shelf",
         "thief", "calf", "elf", "sheaf", "self", "scarf"}


def plural_of(word: str) -> str:
    w = word.lower()
    if w in PLURAL_ONLY or w in SAME:
        return word          # 单复同形 / 恒复数
    if w in IRREGULAR:
        return IRREGULAR[w]
    if w.endswith(("s", "x", "z", "ch", "sh")) or (w.endswith("o") and w[-2:-1] not in "aeiou"):
        return word + "es"
    if re.search(r"[^aeiou]y$", w):
        return word[:-1] + "ies"
    if w.endswith("fe"):
        return word[:-2] + "ves"
    if w.endswith("f") and w in F_VES:
        return word[:-1] + "ves"
    if w.endswith("f") and w != "roof" and w != "belief" and w != "chief" and w != "proof":
        return word[:-1] + "ves"
    return word + "s"


def build():
    d = json.loads(COUNT.read_text(encoding="utf-8")).get("countability", {})
    out = {}
    for w, c in d.items():
        if c in ("C", "B"):
            out[w] = {"singular": w, "plural": plural_of(w), "kind": c}
    OUT.write_text(json.dumps({"plurals": out}, ensure_ascii=False), encoding="utf-8")
    n_irr = sum(1 for v in out.values() if v["plural"].lower() != v["singular"].lower() + "s" and v["plural"].lower() != v["singular"].lower()[:-1] + "ies" and v["plural"] != v["singular"] + "es")
    print(f"可数/均可名词 {len(out)} 个 → 复数已生成 | 非规则(+s)复数约 {n_irr} 个")


if __name__ == "__main__":
    build()
