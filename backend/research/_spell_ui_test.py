# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/study", wait_until="networkidle")
    pg.wait_for_timeout(800)
    pg.click("text=拼写训练"); pg.wait_for_timeout(800)
    pg.fill("#spellInput", "zzzzwrong")
    pg.click("text=检查"); pg.wait_for_timeout(700)
    fb = pg.inner_text("#spellFb") if pg.query_selector("#spellFb") else "NO FB"
    print("spell fb:", fb[:120].replace("\n", " | "))
    b.close()
