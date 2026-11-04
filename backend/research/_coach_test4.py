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
    # 一路做（跟做故意错一次，produce 全错）
    steps = 0; follow_i = 0
    while steps < 90:
        steps += 1
        pg.wait_for_timeout(110)
        nxt = pg.query_selector(".coach-bottom .coach-go")
        if nxt:
            pg.click(".coach-bottom .coach-go"); continue
        o = pg.query_selector_all(".coach-opt")
        if o:
            follow_i += 1
            # 第一个跟做故意错（点 B），其余点 A
            pick = "B" if follow_i == 1 else "A"
            pg.click(".coach-opt[data-k=%s]" % pick); pg.wait_for_timeout(160)
            pg.click(".coach-bottom .coach-go"); continue
        inp = pg.query_selector("#produceInpC")
        if inp:
            pg.fill("#produceInpC", "wrong x"); pg.click("#produceGoC"); pg.wait_for_timeout(160)
            pg.click(".coach-bottom .coach-go"); continue
        if pg.query_selector(".coach-dash"):
            print("=== wrap dash ===")
            print(pg.inner_text(".coach-dash")[:400].replace("\n", " | "))
            pg.screenshot(path=r"D:\远程传输\VocaFlash\backend\research\coach_test_06_dash.png")
            # 打卡
            pg.click(".coach-go"); pg.wait_for_timeout(600)
            break
        if pg.query_selector(".coach-go"):
            pg.click(".coach-go")
        else:
            break
    # 回目录看徽标
    pg.wait_for_selector(".tut-item", timeout=10000)
    badge = pg.query_selector('.tut-item[data-id="1"] .pill.red')
    print("list badge:", badge.inner_text() if badge else "NONE")
    # 重新打开，复习题应优先
    pg.click('.tut-item[data-id="1"]')
    pg.wait_for_selector("#coachRoot", timeout=15000)
    pg.wait_for_timeout(500)
    first = pg.inner_text("#coachInner")
    print("first step card:", first[:80].replace("\n", " | "))
    print("progress:", pg.inner_text("#cpText"))
    # 第一个若是复习跟做
    if pg.query_selector(".coach-opt"):
        print("review follow first, q:", pg.inner_text(".coach-q")[:60])
    print("errors:", errs)
    b.close()
