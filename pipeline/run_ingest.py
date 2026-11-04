# -*- coding: utf-8 -*-
"""01 编排下的 08 入库执行 + 服务自测（开发库 pipeline/dev.db）。"""
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from ingest_service import AssetIngestService, IngestRequest, Rejected, Blocked  # noqa: E402

PIPE = ROOT / "pipeline"
DEV = PIPE / "dev.db"
TOKEN = os.environ.get("ASSET_INGEST_TOKEN", "dev-token-local")
os.environ["ASSET_INGEST_TOKEN"] = TOKEN

cases = {c["case_id"]: c for c in json.load(open(PIPE / "cases.json", encoding="utf-8"))}
cands = json.load(open(PIPE / "candidates.json", encoding="utf-8"))
audit = {}
for f in ("audit_06.json", "audit_06b.json"):
    fp = PIPE / f
    if fp.exists():
        audit.update({a["candidate_id"]: a for a in json.load(open(fp, encoding="utf-8"))})
learn = {x["case_id"]: x for x in json.load(open(PIPE / "teaching_07.json", encoding="utf-8"))}


def build_meta(cand):
    case = cases[cand["case_id"]]
    if cand["asset_type"] == "real_photo":
        return {"record_id": case["record_id"], "source_site": "pixabay",
                "source_url": case.get("image_url") or "",
                "license_name": "Pixabay Content License",
                "license_url": "https://pixabay.com/service/license-summary/",
                "license_status": "license_inferred",
                "license_basis": "source_site=pixabay（历史抓取，无逐图授权快照）"}
    if cand["asset_type"] == "programmatic_card":
        return {"record_id": case["record_id"], "spec_version": "CARD-SPEC-1.1",
                "card_spec": json.dumps({"word": case["word"], "meaning": case["meaning"],
                                         "canvas": [900, 620], "locale": "zh-CN",
                                         "renderer": "backend/tools/fill_icon_images.py::make_card"},
                                        ensure_ascii=False)}
    meta = {"record_id": case["record_id"], "fallback_reason": "historical ai image"}
    for k in ("model", "generation_task_id", "prompt_en_used"):
        if cand.get("ai_metadata", {}).get(k):
            meta[k] = cand["ai_metadata"][k]
    return meta


results, rejected = [], []
svc = AssetIngestService(str(DEV), TOKEN)

# ---------- 服务自测（先跑，证明门槛有效） ----------
self_tests = []


def st(name, fn):
    try:
        fn()
        self_tests.append({"test": name, "result": "ALLOWED"})
    except (Rejected, Blocked, sqlite3.Error) as e:
        self_tests.append({"test": name, "result": f"REJECTED: {e}"})


sample = cands[0]
# 1) 错误令牌
st("wrong token", lambda: svc.authenticate("asset-engineer", "bad-token"))
# 2) 错误角色
st("wrong role", lambda: svc.authenticate("image-retriever", TOKEN))
# 3) 未 PASS
st("verdict REVISE", lambda: svc.ingest(IngestRequest(
    "T", "asset-engineer", sample["sense_id"], sample["asset_type"], sample["file_path"],
    sample["sha256"], "REVISE", "verified", "visual-auditor", build_meta(sample)), TOKEN))
# 4) sha 被篡改
st("sha tampered", lambda: svc.ingest(IngestRequest(
    "T", "asset-engineer", sample["sense_id"], sample["asset_type"], sample["file_path"],
    "0" * 64, "PASS", "verified", "visual-auditor", build_meta(sample)), TOKEN))
# 5) 文件不存在
st("file missing", lambda: svc.ingest(IngestRequest(
    "T", "asset-engineer", sample["sense_id"], sample["asset_type"], "pipeline/candidates/real/nope.jpg",
    sample["sha256"], "PASS", "verified", "visual-auditor", build_meta(sample)), TOKEN))

# ---------- 正式遍历 ----------
for cand in cands:
    case = cases[cand["case_id"]]
    a = audit.get(cand["candidate_id"], {})
    req = IngestRequest(
        task_id=f"VF-RUN-20-{cand['case_id']}", agent_id="asset-engineer", sense_id=cand["sense_id"],
        asset_type=cand["asset_type"], file_path=cand["file_path"], sha256=cand["sha256"],
        verdict=a.get("verdict", "REVISE"), verification_status=a.get("verification_status", "not_verified"),
        verdict_by="visual-auditor", payload={**build_meta(cand),
                                              "verdict_reason": "; ".join(a.get("reasons", []))[:200]},
        version=1)
    try:
        res = svc.ingest(req, TOKEN)
        results.append({"case_id": cand["case_id"], "word": cand["word"], "asset_type": cand["asset_type"],
                        "verdict": a.get("verdict"), **res})
    except (Rejected, Blocked) as e:
        rejected.append({"case_id": cand["case_id"], "word": cand["word"],
                         "asset_type": cand["asset_type"], "verdict": a.get("verdict"),
                         "reason": str(e)})
        svc.record_rejected(req, str(e))

# ---------- 幂等复跑 ----------
idem = []
for r in results[:3]:
    cand = next(c for c in cands if c["case_id"] == r["case_id"])
    a = audit.get(cand["candidate_id"], {})
    again = svc.ingest(IngestRequest(
        f"VF-RUN-20-{cand['case_id']}-RETRY", "asset-engineer", cand["sense_id"], cand["asset_type"],
        cand["file_path"], cand["sha256"], "PASS", "verified", "visual-auditor", build_meta(cand)), TOKEN)
    idem.append({"case_id": r["case_id"], "first": r["asset_id"], "second_status": again["status"],
                 "same_asset": again["asset_id"] == r["asset_id"]})

con = sqlite3.connect(f"file:{DEV}?mode=ro", uri=True)
summary = {
    "assets_total": con.execute("SELECT COUNT(*) FROM assets").fetchone()[0],
    "by_type": con.execute("SELECT asset_type, COUNT(*) FROM assets GROUP BY 1").fetchall(),
    "asset_file": con.execute("SELECT COUNT(*) FROM asset_file").fetchone()[0],
    "paths": con.execute("SELECT COUNT(*) FROM asset_file_path").fetchone()[0],
    "log": con.execute("SELECT result, COUNT(*) FROM asset_ingest_log GROUP BY 1").fetchall(),
    "fk_check": con.execute("PRAGMA foreign_key_check").fetchall(),
    "view_rows": con.execute("SELECT COUNT(*) FROM assets_full").fetchone()[0],
    "view_consistent": con.execute(
        "SELECT COUNT(*) FROM assets_full v JOIN senses s ON s.sense_id=v.sense_id WHERE v.word_id<>s.word_id"
    ).fetchone()[0],
}
con.close()

out = {"self_tests": self_tests, "ingested": results, "rejected": rejected, "idempotency": idem, "summary": summary}
json.dump(out, open(PIPE / "ingest_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({"self_tests": self_tests, "ingested": len(results), "rejected": rejected,
                  "idempotency": idem, "summary": summary}, ensure_ascii=False, indent=1))
