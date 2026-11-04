# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    def onerr(e):
        print("PAGEERROR:", str(e))
        print("STACK:", e.stack)
    pg.on("pageerror", onerr)
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    for _ in range(4):
        pg.wait_for_timeout(200)
        pg.click(".coach-go")
    pg.wait_for_timeout(500)
    b.close()
