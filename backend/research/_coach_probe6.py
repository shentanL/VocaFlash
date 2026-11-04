# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    # 退出带教
    pg.click(".coach-exit")
    pg.wait_for_timeout(600)
    print("coach exited; coachRoot:", pg.query_selector("#coachRoot") is not None)
    # 现在滚动模式应已渲染（含 hlEn 调用）
    print("lessonBody exists:", pg.query_selector("#lessonBody") is not None)
    print("errors so far:", errs)
    b.close()
