# -*- coding: utf-8 -*-
"""上传大小限制（D-04）：统一流式上限，防止大文件读满内存。"""
from fastapi import HTTPException

MAX_UPLOAD_BYTES = 15 * 1024 * 1024


async def read_upload_limited(file, max_bytes: int = MAX_UPLOAD_BYTES) -> bytes:
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"文件超过 {max_bytes // (1024 * 1024)}MB 上限")
    return data


def read_stream_limited(fp, max_bytes: int = MAX_UPLOAD_BYTES) -> bytes:
    data = fp.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"文件超过 {max_bytes // (1024 * 1024)}MB 上限")
    return data
