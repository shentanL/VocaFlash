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
    for _ in range(3):
        pg.wait_for_timeout(150)
        pg.click(".coach-bottom .coach-go")
    print("progress before exit:", pg.inner_text("#cpText"))
    pg.click(".coach-exit")
    pg.wait_for_timeout(400)
    # 回目录再重开
    pg.click("#backBtn")
    pg.wait_for_selector(".tut-item", timeout=10000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    pg.wait_for_timeout(600)
    print("progress after reopen:", pg.inner_text("#cpText"))
    # 一路完成
    steps = 0
    while steps < 90:
        steps += 1
        pg.wait_for_timeout(120)
        nxt = pg.query_selector(".coach-bottom .coach-go")
        if nxt:
            pg.click(".coach-bottom .coach-go"); continue
        opts = pg.query_selector_all(".coach-opt")
        if opts:
            pg.click(".coach-opt[data-k=A]"); pg.wait_for_timeout(200)
            pg.click(".coach-bottom .coach-go"); continue
        inp = pg.query_selector("#produceInpC")
        if inp:
            pg.fill("#produceInpC", "wrong x"); pg.click("#produceGoC"); pg.wait_for_timeout(200)
            pg.click(".coach-bottom .coach-go"); continue
        if pg.query_selector(".coach-go"):
            pg.click(".coach-go")
        else:
            break
    pg.wait_for_timeout(800)
    ls2 = pg.evaluate("Object.fromEntries(Object.entries(localStorage).filter(([k]) => k.includes('tut_') && /tut_(done|coach|mastery)_1$/.test(k)))")
    print("after finish:", ls2)
    b.close()
