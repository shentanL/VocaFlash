# -*- coding: utf-8 -*-
"""百度智能云 OCR 客户端（通用文字识别·标准含位置版）。

优先于本地 RapidOCR：百度对中文、复杂版式、半透明水印叠加的弱对比文字
识别明显更强，且免费额度个人认证 1000 次/月（超量 0.005 元/次）。

配置：在 backend/.env 加两行
    BAIDU_OCR_API_KEY=你的APIKey
    BAIDU_OCR_SECRET_KEY=你的SecretKey
未配置时 available() 返回 False，系统自动回退本地 RapidOCR（离线可用）。
"""
from __future__ import annotations

import base64
import os
import time
import urllib.parse
import urllib.request

_TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"
_GENERAL_URL = "https://aip.baidubce.com/rest/2.0/ocr/v1/general"
_ACCURATE_URL = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate"

# access_token 缓存（约 30 天有效，按 29 天提前刷新）
_token_cache: dict = {"token": "", "expire": 0.0}


def _env(name: str) -> str:
    return (os.environ.get(name) or "").strip()


class BaiduOCR:
    def __init__(self, api_key: str = "", secret_key: str = ""):
        self.api_key = api_key or _env("BAIDU_OCR_API_KEY")
        self.secret_key = secret_key or _env("BAIDU_OCR_SECRET_KEY")

    def available(self) -> bool:
        return bool(self.api_key and self.secret_key)

    def _token(self) -> str:
        if _token_cache["token"] and time.time() < _token_cache["expire"]:
            return _token_cache["token"]
        q = urllib.parse.urlencode({
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key,
        })
        req = urllib.request.Request(_TOKEN_URL + "?" + q, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            data = __import__("json").load(r)
        token = data.get("access_token") or ""
        expires = data.get("expires_in", 2592000)  # 秒，默认 30 天
        _token_cache["token"] = token
        _token_cache["expire"] = time.time() + expires - 3600
        return token

    def recognize(self, image_path: str, accurate: bool = False) -> dict:
        """识别图片 → 与 RapidOCR 一致的 {text, confidence, lines} 结构。

        accurate=True 用高精度版（单字更准，但版面结构较碎）。
        lines: [{text, score, x, y, x1, y1, x2, y2}]（坐标均为像素，供拆题/下划线定位用）。
        """
        try:
            with open(image_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
        except Exception as e:
            return {"text": "", "confidence": 0.0, "lines": [], "error": f"read_failed: {e}"}
        token = self._token()
        body = urllib.parse.urlencode({"image": b64}).encode()
        url = (_ACCURATE_URL if accurate else _GENERAL_URL) + "?access_token=" + token
        req = urllib.request.Request(url, data=body)
        import json
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        if "error_code" in data:
            return {"text": "", "confidence": 0.0, "lines": [],
                    "error": f"baidu_{data.get('error_code')}: {data.get('error_msg', '')}"}
        words = data.get("words_result") or []
        lines = []
        for it in words:
            w = (it.get("words") or "").strip()
            if not w:
                continue
            loc = it.get("location") or {}
            left = loc.get("left", 0)
            top = loc.get("top", 0)
            wd = loc.get("width", 0)
            ht = loc.get("height", 0)
            lines.append({
                "text": w,
                "score": 1.0,
                "x": round(left + wd / 2, 1),
                "y": round(top + ht / 2, 1),
                "x1": left, "y1": top, "x2": left + wd, "y2": top + ht,
            })
        text = "\n".join(l["text"] for l in lines)
        return {"text": text, "confidence": 1.0, "lines": lines}
