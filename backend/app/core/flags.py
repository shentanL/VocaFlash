# -*- coding: utf-8 -*-
"""学习机制开关（2026-12 F5）：默认开启新行为，环境变量可回滚旧行为。

用法：VOCAFLASH_ROUND_TWO_FLOAT=0 关闭二轮 float；
VOCAFLASH_REVIEW_SPELLING_DECOUPLED=0 恢复拼写错误强制 Again；
VOCAFLASH_ROUND_TWO_MODALITIES=0 关闭二轮题型自适应（全部门禁）；
VOCAFLASH_ROUND_TWO_MERGE=0 关闭标准学习的「中考池 + 专升本核心」二轮合并；
VOCAFLASH_ACTIVE_RECALL_SHARE=0.25 调整二轮主动提取比例。
"""
import os


def _truthy(v: str | None, default: bool) -> bool:
    if v is None or v == "":
        return default
    return v.strip().lower() not in ("0", "false", "off", "no", "n")


def enabled(name: str, default: bool = True) -> bool:
    return _truthy(os.environ.get("VOCAFLASH_" + name.upper()), default)


def number(name: str, default: float) -> float:
    raw = os.environ.get("VOCAFLASH_" + name.upper())
    if raw is None or raw == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default
