# -*- coding: utf-8 -*-
"""08 Asset Engineer 的受控写入服务（开发库专用）。

设计要点（对应 V3.4 裁定）：
- 令牌认证：只接受 asset-engineer 角色；未配置令牌则拒绝服务（503 等价）。
- 六道门槛：PASS ∧ verified、文件存在、sha256 服务端复算、sense 存在且 active、词形 registered、
  类型专属元数据齐全；无 TMP- 前缀。
- 幂等：UNIQUE(sense_id, asset_type, version) + asset_ingest_log；重复提交返回原 asset_id。
- 事务：BEGIN IMMEDIATE，主表 + 子表 + 文件表 + 流水同一事务。
- 每个连接 PRAGMA foreign_keys=ON（该库默认 0）。
- 不提供任意 SQL 接口；只接受结构化 dict。
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
NOW = lambda: datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S+08:00")
ROLE = "asset-engineer"
DEV_TOKEN = os.environ.get("ASSET_INGEST_TOKEN", "")


class Blocked(Exception):
    """环境或前置缺失（不是数据错误）。"""


class Rejected(Exception):
    """数据不满足入库门槛。"""


@dataclass
class IngestRequest:
    task_id: str
    agent_id: str
    sense_id: str
    asset_type: str
    file_path: str
    sha256: str
    verdict: str
    verification_status: str
    verdict_by: str
    payload: dict = field(default_factory=dict)
    version: int = 1


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class AssetIngestService:
    def __init__(self, db_path: str, token: str | None = None):
        self.db_path = db_path
        self.token = token if token is not None else DEV_TOKEN

    # ---------- 认证 ----------
    def authenticate(self, agent_id: str, token: str) -> None:
        if not self.token:
            raise Blocked("ASSET_INGEST_TOKEN 未配置，拒绝提供服务")
        if not _consteq(token, self.token):
            raise Rejected("invalid token")
        if agent_id != ROLE:
            raise Rejected(f"role {agent_id!r} is not authorised to ingest assets")

    # ---------- 连接 ----------
    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
        con.execute("PRAGMA foreign_keys=ON")     # 该库默认 0，必须每连接开启
        con.execute("PRAGMA busy_timeout=5000")
        return con

    # ---------- 入库 ----------
    def ingest(self, req: IngestRequest, token: str) -> dict:
        self.authenticate(req.agent_id, token)

        if req.verdict != "PASS" or req.verification_status != "verified":
            raise Rejected("verdict/verification gate: need PASS + verified")
        if not req.verdict_by:
            raise Rejected("verdict_by is required")
        if req.sense_id.startswith("TMP-"):
            raise Rejected("provisional identity cannot enter formal assets")
        if req.asset_type not in ("real_photo", "programmatic_card", "ai_generated"):
            raise Rejected(f"unknown asset_type {req.asset_type}")

        abspath = os.path.abspath(req.file_path)
        if not os.path.isfile(abspath):
            raise Rejected(f"file does not exist: {req.file_path}")
        real_sha = _sha256(abspath)
        if real_sha != req.sha256:
            raise Rejected("sha256 mismatch (server recomputed)")
        size = os.path.getsize(abspath)
        ext = os.path.splitext(abspath)[1].lower().lstrip(".")
        if ext not in ("jpg", "jpeg", "png", "webp", "gif"):
            raise Rejected(f"unsupported format {ext!r}")

        meta = req.payload or {}
        if req.asset_type == "real_photo":
            missing = [k for k in ("source_site", "license_status") if not meta.get(k)]
            if missing:
                raise Rejected(f"real_photo metadata missing: {missing}")
        elif req.asset_type == "programmatic_card":
            if not meta.get("spec_version") or not meta.get("card_spec"):
                raise Rejected("programmatic_card metadata missing: spec_version/card_spec")
        else:  # ai_generated
            missing = [k for k in ("model", "generation_task_id", "prompt_en_used") if not meta.get(k)]
            if missing:
                raise Rejected(f"ai_generated metadata missing: {missing}")

        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            sense = con.execute(
                "SELECT s.status, l.registry_status, l.lexeme_id FROM senses s "
                "JOIN lexemes l ON l.lexeme_id=s.word_id WHERE s.sense_id=?",
                (req.sense_id,)).fetchone()
            if not sense:
                raise Rejected(f"sense not found: {req.sense_id}")
            if sense[0] != "active":
                raise Rejected(f"sense status {sense[0]} is not active")
            if sense[1] != "registered":
                raise Rejected(f"lexeme registry_status {sense[1]} is not registered")

            existing = con.execute(
                "SELECT asset_id FROM assets WHERE sense_id=? AND asset_type=? AND version=?",
                (req.sense_id, req.asset_type, req.version)).fetchone()
            if existing:
                con.execute("ROLLBACK")
                return {"status": "reused", "asset_id": existing[0], "deduplicated": True}

            try:
                con.execute("INSERT INTO asset_file(sha256,file_format,bytes,created_at) VALUES (?,?,?,?)",
                            (real_sha, ext, size, NOW()))
            except sqlite3.IntegrityError:
                pass  # 内容已在库中，复用
            try:
                con.execute("INSERT INTO asset_file_path(sha256,file_path,source_record_id,is_canonical) "
                            "VALUES (?,?,?,1)", (real_sha, req.file_path, meta.get("record_id")))
            except sqlite3.IntegrityError:
                pass

            asset_id = meta.get("asset_id") or self._make_asset_id(sense[2], req)
            con.execute(
                "INSERT INTO assets(asset_id,sense_id,asset_type,sha256,version,verdict,"
                "verification_status,verdict_by,verdict_at,verdict_reason,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (asset_id, req.sense_id, req.asset_type, real_sha, req.version, "PASS", "verified",
                 req.verdict_by, NOW(), meta.get("verdict_reason", ""), NOW()))

            if req.asset_type == "real_photo":
                con.execute("INSERT INTO assets_real_photo(asset_id,source_url,source_site,license_name,"
                            "license_url,license_status,attribution_required) VALUES (?,?,?,?,?,?,?)",
                            (asset_id, meta.get("source_url", ""), meta.get("source_site", ""),
                             meta.get("license_name", ""), meta.get("license_url", ""),
                             meta.get("license_status", "license_unconfirmed"), 0))
            elif req.asset_type == "programmatic_card":
                con.execute("INSERT INTO assets_card(asset_id,spec_version,card_spec_json,display_truncated) "
                            "VALUES (?,?,?,?)",
                            (asset_id, meta["spec_version"], meta["card_spec"], 0))
            else:
                con.execute("INSERT INTO assets_ai(asset_id,model,generation_task_id,prompt_en_used,"
                            "negative_prompt_used,seed,fallback_reason) VALUES (?,?,?,?,?,?,?)",
                            (asset_id, meta["model"], meta["generation_task_id"],
                             meta.get("prompt_en_used", ""), meta.get("negative_prompt_used", ""),
                             meta.get("seed"), meta.get("fallback_reason", "")))

            con.execute("INSERT INTO asset_ingest_log(task_id,sense_id,asset_type,sha256,version,"
                        "asset_id,result,reason,ingested_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (req.task_id, req.sense_id, req.asset_type, real_sha, req.version,
                         asset_id, "inserted", "", NOW()))
            con.execute("COMMIT")
            return {"status": "inserted", "asset_id": asset_id, "sha256": real_sha, "bytes": size}
        except Exception:
            con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    @staticmethod
    def _make_asset_id(lexeme_id: int, req: IngestRequest) -> str:
        kind = {"real_photo": "REAL", "programmatic_card": "CARD", "ai_generated": "AI"}[req.asset_type]
        return f"ASSET-W{lexeme_id:06d}-{req.sense_id.rsplit('-', 1)[-1]}-{kind}-v{req.version}"

    def record_rejected(self, req: IngestRequest, reason: str) -> None:
        """把被拒记录写入流水（不写 assets），保留审计。"""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT OR IGNORE INTO asset_ingest_log(task_id,sense_id,asset_type,sha256,"
                        "version,asset_id,result,reason,ingested_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (req.task_id, req.sense_id, req.asset_type, req.sha256, req.version,
                         None, "rejected", reason[:300], NOW()))
            con.execute("COMMIT")
        finally:
            con.close()


def _consteq(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a.encode(), b.encode()):
        diff |= x ^ y
    return diff == 0
