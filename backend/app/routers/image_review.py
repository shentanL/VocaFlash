# -*- coding: utf-8 -*-
"""人工审核配图：给「两轮视觉审核都判不合格」的图做最后一次人工裁决。

背景：
    自动审核（严格 + 宽松两轮）在专升本上判定 1218 张「对不上词义」，
    但抽检发现严格审核会误杀（age → 老人与婴儿被判 NO）。
    所以留一个人工兜底：一屏一图，J 通过 / K 剔除。

判定写入 words.image_manual:
    1  人工通过（会和自动通过的图一样显示）
    0  人工否决（永久不显示）
    NULL 未审
"""
from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/images", tags=["images"])

AUTO_PASS = "(image_audit=1 OR ((image_audit IS NULL OR image_audit=0) AND image_audit2=1) OR image_audit3=1)"

# 待审池：自动审核没放过、且人工没介入
BASE = ("image_url IS NOT NULL AND image_url<>'' AND image_manual IS NULL "
        "AND COALESCE(%s, 0) = 0" % AUTO_PASS)

# 最终显示规则：人工判定优先（K 过的即使自动通过也不显示）
SHOW = "(image_manual=1 OR (image_manual IS NULL AND %s))" % AUTO_PASS

# 复查池：自动审核放行的图（含人工已判过的，用于统计）
ENABLED_POOL = ("image_url IS NOT NULL AND image_url<>'' "
                "AND COALESCE(%s, 0) = 1" % AUTO_PASS)

# 待审：池子里人工还没判过的。判完必须移出，否则会一直返回同一张。
ENABLED = ENABLED_POOL + " AND image_manual IS NULL"

# 只看「最宽松审核」放行的（scope=lenient）：这批最容易配错，优先复查
LENIENT = ("image_url IS NOT NULL AND image_url<>'' AND image_manual IS NULL "
           "AND image_audit3=1")


class VerdictBody(BaseModel):
    word_id: int
    keep: bool


def _db(request):
    return request.app.state.db


@router.get("/review/stats")
def review_stats(request: Request, scope: str = "pending", deck: int = 0):
    db = _db(request)
    dk = (" AND deck_id=%d" % deck) if deck else ""
    if scope == "enabled":
        pool = ENABLED_POOL + dk
        total = db._query("SELECT COUNT(*) FROM words WHERE " + pool)[0][0]
        done = db._query("SELECT COUNT(*) FROM words WHERE " + pool
                         + " AND image_manual IS NOT NULL")[0][0]
    else:
        cond = (LENIENT if scope == "lenient" else BASE) + dk
        total = db._query("SELECT COUNT(*) FROM words WHERE " + cond)[0][0]
        done = 0
    return {"scope": scope, "total": total, "done": done,
            "remaining": total - done, "kept": 0}


@router.get("/review/next")
def review_next(request: Request, scope: str = "pending", deck: int = 0):
    """取下一张待审。scope=enabled 时审已启用的图，deck=2 只看专升本。"""
    db = _db(request)
    cond = (LENIENT if scope == "lenient"
            else (ENABLED if scope == "enabled" else BASE))
    if deck:
        cond += " AND deck_id=%d" % deck
    rows = db._query(
        "SELECT id, word, meaning, phonetic, image_url FROM words WHERE " + cond
        + " ORDER BY exam_freq DESC, id LIMIT 1")
    if not rows:
        return {"done": True}
    r = rows[0]
    return {"done": False, "id": r[0], "word": r[1], "meaning": r[2],
            "phonetic": r[3], "image_url": r[4]}


@router.post("/review/verdict")
def review_verdict(body: VerdictBody, request: Request):
    db = _db(request)
    db._execute("UPDATE words SET image_manual=? WHERE id=?",
                (1 if body.keep else 0, body.word_id))
    db._conn.commit()
    return {"ok": True}


@router.post("/review/undo")
def review_undo(request: Request, word_id: int = 0):
    """撤回人工判定。传 word_id 就精确撤回当前卡片，否则退化为最近一张。"""
    db = _db(request)
    if word_id:
        wid = word_id
    else:
        rows = db._query(
            "SELECT id FROM words WHERE image_manual IS NOT NULL ORDER BY id DESC LIMIT 1")
        if not rows:
            return {"ok": False}
        wid = rows[0][0]
    db._execute("UPDATE words SET image_manual=NULL WHERE id=?", (wid,))
    db._conn.commit()
    return {"ok": True, "word_id": wid}


@router.get("/intelligence/stats")
def intelligence_stats(request: Request):
    """图像智能审计：审批状态 / 视觉资格 / 分类 / 来源 / 许可 / 重复粗检。"""
    db = _db(request)
    def _group(col):
        rows = db._query(
            f"SELECT COALESCE(NULLIF({col},''),'(空)'), COUNT(*) FROM words"
            f" WHERE COALESCE(image_url,'')<>'' GROUP BY 1 ORDER BY 2 DESC")
        return {str(a): int(b) for a, b in rows}
    dup = db._query(
        "SELECT COUNT(*) FROM (SELECT image_sha256 FROM words"
        " WHERE COALESCE(image_sha256,'')<>'' GROUP BY image_sha256 HAVING COUNT(*)>1)")
    return {
        "with_image": db._query("SELECT COUNT(*) FROM words WHERE COALESCE(image_url,'')<>''")[0][0],
        "by_status": _group("image_status"),
        "by_eligibility": _group("image_eligibility"),
        "by_category": _group("image_category"),
        "by_source": _group("image_source"),
        "by_license": _group("image_license"),
        "by_license_status": _group("image_license_status"),
        "by_validation_reason": _group("image_validation_reason"),
        "validation_version": (db._query(
            "SELECT image_validation_version FROM words WHERE COALESCE(image_validation_version,'')<>'' LIMIT 1"
        ) or [[""]])[0][0],
        "duplicate_sha_groups": int(dup[0][0] or 0),
    }
