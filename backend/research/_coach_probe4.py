# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    errs = []
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    t = pg.evaluate("typeof hlEn")
    print("typeof hlEn:", t)
    t2 = pg.evaluate("typeof launchCoach")
    print("typeof launchCoach:", t2)
    # 直接调用 hlEn 看是否可用
    try:
        r = pg.evaluate("hlEn('Hello world', ['world'])")
        print("hlEn call:", r)
    except Exception as e:
        print("hlEn call err:", e)
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    for _ in range(4):
        pg.wait_for_timeout(200)
        pg.click(".coach-go")
    pg.wait_for_timeout(400)
    print("progress:", pg.inner_text("#cpText"))
    print("errors:", errs[-5:])
    b.close()
