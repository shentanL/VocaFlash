# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    print("step1 bottom html:", pg.inner_html("#coachBottom")[:200])
    pg.click(".coach-go")
    pg.wait_for_timeout(500)
    print("step2 card html:", pg.inner_html("#coachInner")[:300])
    print("step2 bottom html:", pg.inner_html("#coachBottom")[:300])
    print("has coach-go:", pg.query_selector(".coach-go") is not None)
    b.close()
