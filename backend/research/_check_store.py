# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    s = pg.evaluate("JSON.stringify(Object.keys(localStorage))")
    print("keys:", s)
    # 看 store 实现
    src = pg.evaluate("document.querySelector('script[src*=app.js]').src")
    print("app.js:", src)
    b.close()
