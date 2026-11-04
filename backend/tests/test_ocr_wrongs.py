# -*- coding: utf-8 -*-
"""OCR 服务与拍照错题接口测试：阅读顺序排序 + /ocr 预览接口（mock 引擎）。"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from app.core.ocr import OCRService
from app.main import create_app


class _FakeRes:
    """模拟 RapidOCR 返回（故意乱序，验证阅读顺序排序）。"""
    def __init__(self):
        self.txts = ("A. which B. why", "21. The reason", "22.")
        self.scores = (0.9, 0.95, 0.98)
        # 行1: 21(左, y=50) + A选项(右, y=55)；行2: 22(y=120)
        self.boxes = [
            [[520, 53], [760, 52], [760, 82], [520, 83]],   # A. which（右）
            [[40, 50], [300, 49], [300, 80], [40, 81]],     # 21. The reason（左）
            [[40, 120], [120, 120], [120, 150], [40, 150]], # 22.
        ]


class TestOCRService(unittest.TestCase):
    def test_reading_order_sorting(self):
        r = OCRService._to_result(_FakeRes())
        texts = [l["text"] for l in r["lines"]]
        # 21（左，y=50）应在 A. which（右，y=53）之前；22 最后
        self.assertEqual(texts, ["21. The reason", "A. which B. why", "22."])
        self.assertIsNone(r["error"])

    def test_to_result_keeps_bbox_for_cropping(self):
        r = OCRService._to_result(_FakeRes())
        line = r["lines"][0]
        self.assertIn("x1", line)
        self.assertIn("y1", line)
        self.assertIn("x2", line)
        self.assertIn("y2", line)
        # 21. The reason 的包围盒
        self.assertEqual(line["x1"], 40)
        self.assertEqual(line["y1"], 49)
        self.assertEqual(line["x2"], 300)
        self.assertEqual(line["y2"], 81)

    def test_detect_underlines_finds_blank_line(self):
        import cv2
        import numpy as np
        img = np.full((200, 400, 3), 255, np.uint8)
        cv2.line(img, (50, 100), (300, 100), (0, 0, 0), 3)
        uls = OCRService.detect_underlines(img)
        self.assertTrue(len(uls) >= 1, f"应检测到下划线，实际 {uls}")
        u = uls[0]
        self.assertLess(u["x1"], 60)
        self.assertGreater(u["x2"], 290)

    def test_insert_underline_marks(self):
        uls = [
            {"x1": 30, "y1": 100, "x2": 60, "y2": 103},    # 在行左侧 -> 行首
            {"x1": 190, "y1": 100, "x2": 220, "y2": 103},  # 在行内部 -> 行中
            {"x1": 440, "y1": 100, "x2": 500, "y2": 103},  # 在行右侧 -> 行尾
        ]
        lines = [{"text": "The fact is we know it all.", "x1": 100, "y1": 95,
                  "x2": 400, "y2": 110}]
        out = OCRService.insert_underline_marks(lines, uls)
        self.assertTrue(out[0]["text"].startswith("____ "))
        self.assertIn("____", out[0]["text"])
        self.assertTrue(out[0]["text"].endswith("____"))

    def test_filter_noise_removes_underline_fragment(self):
        uls = [{"x1": 100, "y1": 50, "x2": 200, "y2": 54}]
        lines = [
            {"text": "cle", "x1": 120, "y1": 46, "x2": 150, "y2": 58},  # 骑在下划线上 -> 删
            {"text": "A. which", "x1": 60, "y1": 40, "x2": 120, "y2": 60},  # 长句保留
            {"text": "ted", "x1": 5, "y1": 80, "x2": 25, "y2": 100},  # 左边距碎片 -> 删
            {"text": "(C)1.", "x1": 80, "y1": 30, "x2": 120, "y2": 45},  # 题号保留
        ]
        out = OCRService.filter_noise(lines, uls)
        texts = [l["text"] for l in out]
        self.assertNotIn("cle", texts)
        self.assertNotIn("ted", texts)
        self.assertIn("A. which", texts)
        self.assertIn("(C)1.", texts)


def make_client():
    # ignore_cleanup_errors: Windows 上 OCR/SQLite 句柄释放有延迟, 删目录偶发 WinError 145,
    # 不能让临时目录清理把整条用例判为 ERROR(2026-10)
    tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    app = create_app(str(Path(tmp.name) / "t.db"))
    client = TestClient(app)
    client.__enter__()
    client._tmp = tmp
    return client


class TestWrongsOcrApi(unittest.TestCase):
    def setUp(self):
        self.client = make_client()
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self.client.__exit__(None, None, None)
        self.client.close()
        try:
            self.client.app.state.db.close()   # 先关 SQLite 连接, 否则目录被占用删不掉
        except Exception:
            pass
        self.client._tmp.cleanup()

    def test_ocr_returns_underlines_and_blank_marks(self):
        # 下划线变成题干里的 ____：/api/wrongs/ocr 返回 underlines，且文本里出现 ____
        svc = OCRService()
        svc.recognize = mock.Mock(return_value={
            "text": "Q one here for test.\nA. a B. b C. c D. d",
            "confidence": 0.9,
            "lines": [
                {"text": "Q one here for test.", "score": 0.9, "x": 150, "y": 50,
                 "x1": 100, "y1": 40, "x2": 300, "y2": 70},
                {"text": "A. a B. b C. c D. d", "score": 0.9, "x": 150, "y": 80,
                 "x1": 100, "y1": 75, "x2": 400, "y2": 95},
            ],
            "error": None})
        self.client.app.state.ocr = svc
        with mock.patch.object(OCRService, "detect_underlines",
                               return_value=[{"x1": 140, "y1": 48, "x2": 160, "y2": 52}]):
            r = self.client.post("/api/wrongs/ocr",
                                 files={"file": ("q.png", b"\x89PNG\r\n\x1a\nfakepng", "image/png")})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(len(d["underlines"]), 1)
        self.assertEqual(d["crops"], [])  # 截图功能已按用户要求砍掉
        self.assertIn("____", d["ocr"]["text"])

    def test_classify_returns_ai_categories(self):
        # AI 批量判定题型 + 正确答案
        ai = mock.Mock()
        ai.classify_questions = mock.Mock(return_value={
            "source": "ai",
            "items": [{"no": 1, "category": "从句·名词性", "answer": "A", "reason": "主语从句"}],
        })
        self.client.app.state.ai_tutor = ai
        r = self.client.post("/api/wrongs/classify", json={
            "items": [{"no": 1, "question": "Q one here for test.", "options": {"A": "a", "B": "b"}}]})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["source"], "ai")
        self.assertEqual(d["items"][0]["category"], "从句·名词性")
        self.assertEqual(d["items"][0]["answer"], "A")

    def test_handboost_returns_marks(self):
        # 手写增强：/api/wrongs/handboost 重识别并返回带作答标记的题目
        svc = OCRService()
        svc.recognize = mock.Mock(return_value={
            "text": "21. Q one here.", "confidence": 0.9,
            "lines": [{"text": "21. Q one here.", "score": 0.9, "x": 100, "y": 50,
                       "x1": 50, "y1": 40, "x2": 300, "y2": 70}],
            "error": None})
        svc.recognize_handwritten = mock.Mock(return_value={
            "text": "(C)21. Q one here for test.\nA. a B. b C. c D. d",
            "confidence": 0.8,
            "lines": [
                {"text": "(C)21. Q one here for test.", "score": 0.8, "x": 100, "y": 50,
                 "x1": 50, "y1": 40, "x2": 300, "y2": 70},
                {"text": "A. a B. b C. c D. d", "score": 0.8, "x": 100, "y": 80,
                 "x1": 50, "y1": 75, "x2": 300, "y2": 95},
            ],
            "error": None})
        self.client.app.state.ocr = svc
        r = self.client.post("/api/wrongs/ocr",
                             files={"file": ("q.png", b"\x89PNG\r\n\x1a\nfakepng", "image/png")})
        img_path = r.json()["image_path"]
        r2 = self.client.post("/api/wrongs/handboost", json={"image_path": img_path})
        self.assertEqual(r2.status_code, 200)
        d = r2.json()
        self.assertGreaterEqual(d["count"], 1)
        self.assertEqual(d["questions"][0]["marked_answers"], ["C"])

    def test_ocr_preview_and_save(self):
        # mock OCR 引擎：/api/wrongs/ocr 只保存图片并返回识别结果，不入库
        svc = OCRService()
        svc.recognize = mock.Mock(return_value={
            "text": "21. 他建议我们立刻开会。", "confidence": 0.98,
            "lines": [], "error": None})
        self.client.app.state.ocr = svc

        r = self.client.post("/api/wrongs/ocr",
                             files={"file": ("q.png", b"\x89PNG\r\n\x1a\nfakepng", "image/png")})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertTrue(d["image_path"].startswith("uploads/wrongs/"))
        self.assertEqual(d["ocr"]["text"], "21. 他建议我们立刻开会。")

        # 保存（带 image_path + 编辑后题干）
        r2 = self.client.post("/api/wrongs", json={
            "question": "21. 他建议我们立刻开会。", "correct_answer": "B",
            "category": "虚拟语气", "image_path": d["image_path"]})
        self.assertEqual(r2.status_code, 200)
        item = r2.json()
        self.assertEqual(item["source_type"], "photo")
        self.assertEqual(item["image_path"], d["image_path"])

    def test_parse_returns_questions_and_marked(self):
        r = self.client.post("/api/wrongs/parse", json={
            "text": "(C)1. Q one here.\nA. a B. b C. c D. d\n"
                    "(B)2. Q two here.\nA. e B. f C. g D. h\n"})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertGreaterEqual(d["count"], 2)
        self.assertIn("questions", d)
        self.assertEqual(d["questions"][0]["marked_answers"], ["C"])
        self.assertEqual(d["questions"][1]["marked_answers"], ["B"])
        self.assertIn("all_marked", d)
    def test_list_filter_by_category(self):
        # 按题型筛选：错题本覆盖完形/阅读/翻译/写作等所有题型，可按 category 过滤
        self.client.post("/api/wrongs/batch", json={
            "items": [
                {"question": "Q cloze one here.", "correct_answer": "A",
                 "category": "完形填空", "options": {"A": "a", "B": "b"}},
                {"question": "Q reading one here.", "correct_answer": "B",
                 "category": "阅读理解·四选一", "options": {"A": "a", "B": "b"}},
                {"question": "Q writing one here.", "correct_answer": "（自拟）",
                 "category": "写作", "options": {}},
            ],
            "image_path": ""})
        r = self.client.get("/api/wrongs", params={"category": "完形填空"})
        self.assertEqual(r.json()["total"], 1)
        self.assertEqual(r.json()["items"][0]["category"], "完形填空")
        r2 = self.client.get("/api/wrongs", params={"category": "写作"})
        self.assertEqual(r2.json()["total"], 1)
        self.assertEqual(r2.json()["items"][0]["correct_answer"], "（自拟）")

    def test_batch_import_all_questions(self):
        r = self.client.post("/api/wrongs/batch", json={
            "items": [
                {"question": "Q one here.", "correct_answer": "C",
                 "options": {"A": "a", "B": "b", "C": "c", "D": "d"}},
                {"question": "Q two here.", "correct_answer": "B", "options": {}},
                {"question": "   ", "correct_answer": ""},
            ],
            "image_path": "uploads/wrongs/test.png"})
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertEqual(d["count"], 2)  # 空题被跳过
        self.assertEqual(d["items"][0]["correct_answer"], "C")
        self.assertEqual(d["items"][0]["source_type"], "photo")
        self.assertEqual(d["items"][0]["image_path"], "uploads/wrongs/test.png")
        # 全部入错题本后列表应有 2 条
        lst = self.client.get("/api/wrongs").json()
        self.assertGreaterEqual(lst["total"], 2)


