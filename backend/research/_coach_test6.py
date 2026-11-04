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
    # 走到第一个跟做
    for _ in range(10):
        if pg.query_selector(".coach-opt"):
            break
        pg.click(".coach-bottom .coach-go"); pg.wait_for_timeout(150)
    # 故意点错（B/C/D）
    pg.click(".coach-opt[data-k=B]")
    pg.wait_for_timeout(350)
    print("fb:", pg.inner_text("#coachFb")[:160].replace("\n", " | "))
    # 点 AI 讲解
    ai = pg.query_selector(".coach-ai")
    print("AI button exists:", ai is not None)
    if ai:
        ai.click()
        pg.wait_for_selector(".coach-ai-out", timeout=45000)
        print("AI output:", pg.inner_text(".coach-ai-out")[:220].replace("\n", " | "))
    print("errors:", errs)
    b.close()
