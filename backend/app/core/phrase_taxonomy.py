# -*- coding: utf-8 -*-
"""浙江统招专升本固定搭配统一分类（5 类，全库唯一口径）。

所有固定搭配数据源（zsb_phrases / phrase_detail / phrase_core500）与前端筛选
必须使用同一套分类名与顺序；一条短语只能属于一个分类。
"""
PHRASE_CATEGORIES = [
    "动词短语",
    "介词短语",
    "形容词/副词短语",
    "固定句式",
    "数量短语",
]
PHRASE_CATEGORY_SET = frozenset(PHRASE_CATEGORIES)
_ORDER = {c: i for i, c in enumerate(PHRASE_CATEGORIES)}
# 旧 13 类 → 新 5 类，供迁移/兼容使用
LEGACY_CATEGORY_MAP = {
    "动词短语": "动词短语", "动词+sb+to do": "动词短语", "只接 to do": "动词短语",
    "只接 doing": "动词短语", "to doing 易混": "动词短语", "使役/感官动词": "动词短语",
    "介词短语": "介词短语", "复杂介词": "介词短语",
    "be+形+介词": "形容词/副词短语", "副词短语": "形容词/副词短语",
    "固定句式": "固定句式", "关联短语": "固定句式",
    "数量短语": "数量短语",
}


def category_order(cat: str) -> int:
    return _ORDER.get(cat, 999)
