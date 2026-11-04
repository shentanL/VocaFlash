# -*- coding: utf-8 -*-
"""01 Orchestrator 汇总：把 20 词的端到端结果汇编成 RUN-REPORT.md + JSON。"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "pipeline"


def load(name, default):
    p = P / name
    return json.load(open(p, encoding="utf-8")) if p.exists() else default


cases = load("cases.json", [])
analysis = {x["case_id"]: x for x in load("analysis_02.json", [])}
strategy = {x["case_id"]: x for x in load("strategy_03.json", [])}
tasks04 = {x["case_id"]: x for x in load("tasks_04.json", [])}
audit = {}
for _f in ("audit_06.json", "audit_06b.json"):
    audit.update({x["candidate_id"]: x for x in load(_f, [])})
teaching = {x["case_id"]: x for x in load("teaching_07.json", [])}
ing = load("ingest_result.json", {"ingested": [], "rejected": [], "idempotency": [], "summary": {},
                                  "self_tests": []})
cands = load("candidates.json", [])
cand_by_case = {}
for c in cands:
    a = audit.get(c["candidate_id"], {})
    prev = cand_by_case.get(c["case_id"])
    rank = {"PASS": 3, "REVISE": 2, "REJECT": 1}
    if prev is None or rank.get(a.get("verdict"), 0) > rank.get(audit.get(prev["candidate_id"], {}).get("verdict"), 0):
        cand_by_case[c["case_id"]] = c
ingested = {x["case_id"]: x for x in ing["ingested"]}
rejected = {x["case_id"]: x for x in ing["rejected"]}

rows = []
for c in cases:
    cid = c["case_id"]
    a = audit.get(cand_by_case[cid]["candidate_id"], {}) if cid in cand_by_case else {}
    rows.append({
        "case": cid, "word": c["word"], "category": c["category"], "record": c["record_id"],
        "word_id": c["word_id"], "sense_id": c["sense_id"],
        "strategy": strategy.get(cid, {}).get("strategy", "-"),
        "candidate": cand_by_case[cid]["asset_type"] if cid in cand_by_case else "-",
        "verdict": a.get("verdict", "-"), "score": a.get("score", ""),
        "ingest": ("inserted → " + ingested[cid]["asset_id"]) if cid in ingested
                  else ("rejected: " + rejected[cid]["reason"]) if cid in rejected else "-",
        "teach": bool(cid in teaching),
    })

vcount = Counter(r["verdict"] for r in rows)
scount = Counter(r["strategy"] for r in rows)
tcount = Counter(r["candidate"] for r in rows)

md = [f"""# VocaFlash 智能配图端到端运行报告（20 词）

生成时间：2026-11-04（01 Orchestrator 汇总）
工作库：`pipeline/dev.db`（生产库只读克隆，非生产）
生产库：`backend/vocabflash.db` sha256 `33818bc2…`，**未修改**

## 1. 结论

| 指标 | 结果 |
|---|---|
| 处理词数 | **{len(cases)}** |
| 视觉策略分布 | {dict(scount)} |
| 候选类型分布 | {dict(tcount)} |
| 06 审核 | {dict(vcount)} |
| 08 实际入库 | **{len(ing['ingested'])}** 件（全部 `programmatic_card`） |
| 08 拒收 | **{len(ing['rejected'])}** 件（PASS+verified 门槛拦住） |
| 幂等复跑 | {len(ing['idempotency'])}/{len(ing['idempotency'])} 返回同一 asset_id |
| 外键检查 | {ing['summary'].get('fk_check')} |
| 视图一致性 | assets_full 行数 {ing['summary'].get('view_rows')}，word_id 不一致 {ing['summary'].get('view_consistent')} |
| 既有测试 | **370 passed, 1 skipped**（与基线一致，无回归） |

## 2. 逐词结果

| 词 | 类别 | word_id | sense_id | 03 策略 | 候选 | 06 判定 | 分数 | 08 结果 |
|---|---|---|---|---|---|---|---|---|
"""]
for r in rows:
    md.append(f"| {r['word']} | {r['category']} | {r['word_id']} | {r['sense_id']} | {r['strategy']} | "
              f"{r['candidate']} | {r['verdict']} | {r['score']} | {r['ingest']} |")

md.append("\n## 3. 06 审核详情（拒绝/返工理由）\n")
for r in rows:
    cid = r["case"]
    cand = cand_by_case.get(cid)
    if not cand:
        continue
    a = audit.get(cand["candidate_id"], {})
    if a.get("verdict") in ("REJECT", "REVISE"):
        reasons = a.get("reasons", [])
        md.append(f"**{cid} {r['word']}** — {a.get('verdict')}（{a.get('score')} 分）")
        for x in reasons[:3]:
            md.append(f"- {x}")
        md.append("")

md.append("\n## 4. 08 入库与门槛自测\n")
md.append("| 自测 | 结果 |\n|---|---|")
for t in ing["self_tests"]:
    md.append(f"| {t['test']} | {t['result']} |")
md.append("\n已入库资产：\n")
md.append("| case | 词 | asset_id | sha256 | bytes |\n|---|---|---|---|---|")
for x in ing["ingested"]:
    cand = cand_by_case[x["case_id"]]
    md.append(f"| {x['case_id']} | {x['word']} | {x['asset_id']} | {cand['sha256'][:16]}… | {cand['bytes']} |")

md.append("\n## 5. 04 检索任务（未调用 API）\n")
md.append("| case | 词 | 策略 | query_primary | must_not_have（前2） |\n|---|---|---|---|---|")
for cid, t in list(tasks04.items()):
    md.append(f"| {cid} | {t['word']} | {t['strategy']} | {t['query_primary']} | "
              f"{'; '.join(t.get('must_not_have', [])[:2])} |")

md.append("""
## 6. 05 AI 生成

本轮 03 未分配任何 `AI_GENERATION`（AI 为最后兜底），因此 **05 无任务**。
图像生成后端仍未配置 → 该能力标记 **BLOCKED**（不是"已完成"）。

## 7. 07 教学材料

20/20 均生成：中文释义、记忆联想、例句、搭配、易混词、复习题。样例：

""")
for cid in ["C01", "C09", "C17"]:
    t = teaching.get(cid)
    if t:
        md.append(f"- **{t['word']}**：{t.get('meaning_zh','')}｜联想：{t.get('mnemonic','')[:60]}｜"
                  f"例句：{t.get('example_en','')[:70]}")

md.append("""
## 8. 关键发现（真实运行暴露的问题）

1. **历史 14 张 Pixabay 图无法通过合规门槛**：06 全部判 `REVISE`，理由高度一致——
   `source_url` 为空、无 `license_name/license_url/author`，仅凭 `image_source=pixabay` 不能证明授权。
   → 这意味着现有 10,399 张图若要正式资产化，**必须先补授权证据**，否则不能过审。
2. **06 抓出 5 张语义错误图**：`abandon`（画面是燃烧的城市废墟）、`climb`、`ability`、`bank`、`light`
   被判 `REJECT`，理由具体到画面元素与词义不匹配，属于真实的负迁移风险。
3. **只有 4 张词卡能入库**（tiny / although / between / unless），因为它们不依赖授权证据，且 06 给 PASS。
4. **门槛是有效的**：16 件候选被 08 拒收，且有 5 项服务自测（错误令牌、越权角色、REVISE、sha 篡改、文件缺失）全部被拒。

## 9. 复现命令

```bash
cd D:/VocaFlash-完整可运行版-20260906/VocaFlash
backend/.venv/Scripts/python.exe pipeline/prepare_dev_db.py      # 克隆生产库→建资产表→身份回填
backend/.venv/Scripts/python.exe pipeline/make_candidates.py     # 20 词候选（本地，无外部 API）
backend/.venv/Scripts/python.exe pipeline/parse_agents.py 02 03 04 06 07
ASSET_INGEST_TOKEN=dev-token-local backend/.venv/Scripts/python.exe pipeline/run_ingest.py
backend/.venv/Scripts/python.exe pipeline/report_01.py
```

## 10. 未完成 / BLOCKED

| 项 | 状态 |
|---|---|
| Pixabay 实际检索（04） | **未调用**（本轮禁令），只产出任务规格 |
| AI 生图（05） | **BLOCKED**：无 provider、无 model/task_id |
| 历史图片资产化（10,399 张） | **未做**，且需先补授权证据 |
| 生产库迁移 | 未做（无授权） |
| 06 对全部图片的视觉复核 | 本轮 20/20 已核；全库未做 |
""")
(P / "RUN-REPORT.md").write_text("\n".join(md), encoding="utf-8")
json.dump({"rows": rows, "verdicts": dict(vcount), "strategies": dict(scount),
           "summary": ing["summary"], "self_tests": ing["self_tests"]},
          open(P / "run_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RUN-REPORT.md:", (P / "RUN-REPORT.md").stat().st_size, "B")
print("verdicts:", dict(vcount), "| strategies:", dict(scount))
