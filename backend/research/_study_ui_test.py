# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8300/study", wait_until="networkidle")
    pg.wait_for_timeout(800)
    # 标准学习
    pg.click("text=标准学习"); pg.wait_for_timeout(800)
    print("card exists:", pg.query_selector("#fcard") is not None)
    pg.click("#fcard"); pg.wait_for_timeout(400)
    print("rate row visible:", pg.query_selector('.rate-btn[data-q="3"]') is not None)
    pg.click('.rate-btn[data-q="3"]'); pg.wait_for_timeout(600)
    # 抓 toast
    toast = pg.evaluate("document.querySelector('.toast') ? document.querySelector('.toast').textContent : 'NO TOAST'")
    print("toast:", toast[:80])
    print("errors:", errs)
    b.close()
