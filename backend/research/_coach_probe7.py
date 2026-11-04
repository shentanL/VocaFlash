# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    errs = []
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
    pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    # 走到跟做（点击所有继续按钮直到出现 .coach-opt）
    for _ in range(12):
        if pg.query_selector(".coach-opt"):
            break
        pg.click(".coach-bottom .coach-go")
        pg.wait_for_timeout(150)
    print("reached follow:", pg.query_selector(".coach-opt") is not None)
    pg.click(".coach-opt[data-k=A]")
    pg.wait_for_timeout(500)
    print("fb:", pg.inner_text("#coachFb")[:60].replace("\n", " | "))
    print("bottom html:", pg.inner_html("#coachBottom")[:400])
    print("errors:", errs)
    b.close()
