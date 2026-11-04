# -*- coding: utf-8 -*-
"""把各 Agent 的原始输出解析为结构化 JSON 并做基本校验。

用法：python pipeline/parse_agents.py 02 06 07
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIPE = ROOT / "pipeline"
LOGS = PIPE / "logs"
OUT = {"02": "analysis_02.json", "03": "strategy_03.json", "04": "tasks_04.json",
       "05": "tasks_05.json", "06": "audit_06.json", "07": "teaching_07.json"}


def extract(text: str):
    text = re.sub(r"```(?:json)?", "", text).strip()
    dec = json.JSONDecoder()
    for m in re.finditer(r"[\[{]", text):
        try:
            obj, _ = dec.raw_decode(text[m.start():])
            return obj
        except json.JSONDecodeError:
            continue
    return None


def parse(agent: str) -> dict:
    p = LOGS / f"out-{agent}.log"
    raw = p.read_text(encoding="utf-8", errors="ignore")
    # 去掉末尾 EXIT= 行
    body = re.sub(r"(?m)^EXIT=\d+$", "", raw)
    obj = extract(body)
    info = {"agent": agent, "log_bytes": len(raw), "parsed": obj is not None,
            "exit_ok": "EXIT=0" in raw}
    if obj is None:
        info["error"] = "no JSON found"
        return info
    if isinstance(obj, dict) and "items" in obj:
        obj = obj["items"]
    if not isinstance(obj, list):
        info["error"] = f"expected list, got {type(obj).__name__}"
        return info
    info["count"] = len(obj)
    dst = PIPE / OUT[agent]
    json.dump(obj, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    info["written"] = str(dst.relative_to(ROOT))
    info["keys"] = sorted({k for item in obj if isinstance(item, dict) for k in item})[:12]
    return info


if __name__ == "__main__":
    infos = [parse(a) for a in (sys.argv[1:] or ["02", "06", "07"])]
    print(json.dumps(infos, ensure_ascii=False, indent=1))
