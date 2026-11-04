# -*- coding: utf-8 -*-
"""根据 03 的策略结果，生成 04/05 的提示词文件（不调用任何外部 API）。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "pipeline"
strategy = json.load(open(P / "strategy_03.json", encoding="utf-8"))
cases = {c["case_id"]: c for c in json.load(open(P / "cases.json", encoding="utf-8"))}

retr = [s for s in strategy if s["strategy"] in ("REAL_PHOTO", "SCENE_SEARCH")]
gen = [s for s in strategy if s["strategy"] == "AI_GENERATION"]

p04 = f"""你是 04 Image Retriever。任务 task_id=VF-RUN-20-04。
本轮**不允许调用 Pixabay 或任何网络 API**，只产出可执行的检索任务规格。

输入（策略为 REAL_PHOTO / SCENE_SEARCH 的 {len(retr)} 条）：
{json.dumps([{"case_id": s["case_id"], "word": s["word"], "strategy": s["strategy"],
              "target_sense_seq": s.get("target_sense_seq"),
              "meaning": cases[s["case_id"]]["meaning"]} for s in retr], ensure_ascii=False)}

输出 JSON 数组，每项：case_id, word, strategy, query_primary(英文检索词), query_fallback(场景短语，可空),
must_have[3](画面必须出现的元素), must_not_have[3](必须排除的歧义元素), license_required(true), api_call("NOT_CALLED")。
只输出 JSON。
"""

p05 = f"""你是 05 Image Generator。任务 task_id=VF-RUN-20-05。
本轮**没有任何可用的图像生成后端**，你只能产出生成规格，不得伪造图片、不得声称已生成。

输入（策略为 AI_GENERATION 的 {len(gen)} 条）：
{json.dumps([{"case_id": s["case_id"], "word": s["word"],
              "meaning": cases[s["case_id"]]["meaning"]} for s in gen], ensure_ascii=False)}

输出 JSON 数组，每项：case_id, word, prompt_en, negative_prompt, model(null),
generation_task_id(null), status("BLOCKED"), blocked_reason("no provider configured")。
只输出 JSON。
"""
(P / "prompts").mkdir(exist_ok=True)
(P / "prompts" / "prompt-04.txt").write_text(p04, encoding="utf-8")
(P / "prompts" / "prompt-05.txt").write_text(p05, encoding="utf-8")
print(json.dumps({"retrieval_cases": len(retr), "ai_cases": len(gen)}, ensure_ascii=False))
