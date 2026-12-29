# -*- coding: utf-8 -*-
"""前端安全回归：转义/URL 协议白名单/危险 API 静态检查。"""
import json
import subprocess
import shutil
import unittest
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "frontend" / "assets"


class TestFrontendSecurity(unittest.TestCase):
    def test_escape_html_and_safe_url_via_node(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "node required")
        code = (
            "const s=require(process.argv[1]);"
            "const out=s.escapeHtml('<img src=x onerror=\"alert(1)\"> & \\'q\\'');"
            "const urls=[s.safeUrl('javascript:alert(1)'),s.safeUrl('data:text/html,x'),"
            "s.safeUrl('https://pixabay.com/a.jpg'),s.safeUrl('/study?x=1')];"
            "console.log(JSON.stringify({out,urls}));"
        )
        r = subprocess.run([node, "-e", code, str(ASSETS / "security.js")],
                           capture_output=True, text=True, check=True)
        d = json.loads(r.stdout)
        self.assertNotIn("<img", d["out"])
        self.assertIn("&lt;img", d["out"])
        self.assertIn("&#39;", d["out"])
        self.assertEqual(d["urls"][0], "#")
        self.assertEqual(d["urls"][1], "#")
        self.assertEqual(d["urls"][2], "https://pixabay.com/a.jpg")
        self.assertEqual(d["urls"][3], "/study?x=1")

    def test_no_dangerous_executable_constructs(self):
        for f in ("app.js", "index.js", "study.js", "practice.js", "wrongs.js",
                  "tutorials.js", "ability.js", "weekly.js"):
            txt = (ASSETS / f).read_text(encoding="utf-8")
            for bad in ("eval(", "new Function(", "document.write("):
                self.assertNotIn(bad, txt, f"{f} contains {bad}")

    def test_shared_api_has_timeout_and_get_only_retry(self):
        # 8022909 deliberately retries idempotent GETs on a stale keep-alive
        # connection (8s timeout, 3 attempts); mutations must still run once.
        txt = (ASSETS / "app.js").read_text(encoding="utf-8")
        self.assertIn("AbortController", txt)
        self.assertIn("请求超时", txt)
        self.assertIn("for (let attempt", txt)
        self.assertIn("timeoutMs = isGet ? 8000 : 30000", txt)
        self.assertIn("attempt < (isGet ? 2 : 0)", txt)

    def test_escaped_innerhtml_for_review_explanation(self):
        """AI/OCR 文本输出路径必须经过 esc() 或 textContent。"""
        txt = (ASSETS / "wrongs.js").read_text(encoding="utf-8")
        self.assertIn("esc(", txt)
        # 核心 AI 解释输出不应直接把裸字段拼入 innerHTML
        self.assertNotIn("innerHTML = x.analysis", txt)


if __name__ == "__main__":
    unittest.main()
