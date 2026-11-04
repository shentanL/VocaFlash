# -*- coding: utf-8 -*-
"""视觉大模型 OCR（智谱 GLM-4V-Flash）：整张图直接输出结构化题目+文章。

替代「OCR 文字 + 一堆版面规则」的拼接方案：旋转、排序、两栏、跨页、水印、
串行等问题由视觉模型天然理解，管道从 9 个环节缩成 1 次调用。

配置：在 backend/.env 加一行
    ZHIPU_API_KEY=你的APIKey
未配置时 available() 返回 False，系统自动回退原有 OCR 管道。
"""
from __future__ import annotations

import base64
import json
import os
import urllib.request

_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
_MODEL = "glm-4v-flash"

_EXTRACT_PROMPT = (
    "Extract ALL text from this image exactly as printed, line by line. "
    "First the full passage, then each question and its options. "
    "CRITICAL: preserve the ORIGINAL language — English text must stay in English, "
    "Chinese text must stay in Chinese. NEVER translate anything. "
    "Do not summarize, do not explain, do not add comments."
)


class VisionOCR:
    def __init__(self, api_key: str = ""):
        self.api_key = api_key or (os.environ.get("ZHIPU_API_KEY") or "").strip()

    def available(self) -> bool:
        return bool(self.api_key)

    def extract_text(self, image_path: str) -> dict:
        """整张图 → {text, error}。text 为按阅读顺序的原文。"""
        try:
            with open(image_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
        except Exception as e:
            return {"text": "", "error": f"read_failed: {e}"}
        body = {
            "model": _MODEL,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    {"type": "text", "text": _EXTRACT_PROMPT},
                ],
            }],
            "temperature": 0.1,
        }
        req = urllib.request.Request(
            _API_URL,
            data=json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.api_key,
                     "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.load(r)
            content = data["choices"][0]["message"]["content"]
        except Exception as e:
            return {"text": "", "error": f"api_failed: {e}"}
        # content 可能是 str 或 [{"type":"text","text":"..."}]
        if isinstance(content, list):
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        return {"text": (content or "").strip(), "error": ""}

    @staticmethod
    def _parse_json(text: str):
        """容错解析模型输出（可能带 ```json 包裹或前后杂字）。"""
        if not text:
            return None
        t = text.strip()
        if t.startswith("```"):
            t = t.split("```")[1] if "```" in t[3:] else t[3:]
            if t.startswith("json"):
                t = t[4:]
        start, end = t.find("{"), t.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            return json.loads(t[start:end + 1])
        except Exception:
            return None
