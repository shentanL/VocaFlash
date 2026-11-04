# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click('.tut-item[data-id="2"]')
    pg.wait_for_selector("#coachRoot", timeout=15000)
    steps = 0
    while steps < 90:
        steps += 1
        pg.wait_for_timeout(110)
        if pg.query_selector(".coach-dash"):
            print("DASH found:")
            print(pg.inner_text(".coach-dash").replace("\n", " | ")[:400])
            pg.screenshot(path=r"D:\远程传输\VocaFlash\backend\research\coach_test_06_dash.png")
            break
        nxt = pg.query_selector(".coach-bottom .coach-go")
        if nxt:
            pg.click(".coach-bottom .coach-go"); continue
        o = pg.query_selector_all(".coach-opt")
        if o:
            pg.click(".coach-opt[data-k=A]"); pg.wait_for_timeout(150)
            pg.click(".coach-bottom .coach-go"); continue
        inp = pg.query_selector("#produceInpC")
        if inp:
            pg.fill("#produceInpC", "The teacher is very patient."); pg.click("#produceGoC"); pg.wait_for_timeout(150)
            pg.click(".coach-bottom .coach-go"); continue
        if pg.query_selector(".coach-go"):
            pg.click(".coach-go")
        else:
            break
    b.close()
