# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    for _ in range(10):
        if pg.query_selector(".coach-opt"):
            break
        pg.click(".coach-bottom .coach-go"); pg.wait_for_timeout(150)
    pg.click(".coach-opt[data-k=B]")
    pg.wait_for_timeout(350)
    pg.query_selector(".coach-ai").click()
    pg.wait_for_selector(".coach-ai-out", timeout=45000)
    pg.wait_for_timeout(300)
    pg.screenshot(path=r"D:\远程传输\VocaFlash\backend\research\coach_test_07_ai.png")
    print("saved coach_test_07_ai.png")
    b.close()
