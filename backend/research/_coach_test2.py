# -*- coding: utf-8 -*-
import sys, random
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
    stats = {"follow": 0, "wrong": 0, "retry_seen": 0, "produce": 0}
    steps = 0
    while steps < 80:
        steps += 1
        pg.wait_for_timeout(120)
        nxt = pg.query_selector(".coach-bottom .coach-go")
        if nxt:
            pg.click(".coach-bottom .coach-go"); continue
        opts = pg.query_selector_all(".coach-opt")
        if opts:
            stats["follow"] += 1
            # 随机点一个选项
            pick = random.choice(["A","B","C","D"])
            pg.click(".coach-opt[data-k=%s]" % pick)
            pg.wait_for_timeout(250)
            fb = pg.inner_text("#coachFb")
            if "答对" in fb:
                stats["retry_seen"] += 1 if pg.query_selector(".coach-retry") else 0
            else:
                stats["wrong"] += 1
            pg.click(".coach-bottom .coach-go")
            continue
        inp = pg.query_selector("#produceInpC")
        if inp:
            stats["produce"] += 1
            pg.fill("#produceInpC", "wrong x")
            pg.click("#produceGoC"); pg.wait_for_timeout(250)
            pg.click(".coach-bottom .coach-go")
            continue
        if pg.query_selector(".coach-go"):
            pg.click(".coach-go")
        elif not pg.query_selector("#coachRoot"):
            break
        else:
            print("stuck at", steps, pg.inner_html("#coachInner")[:150]); break
    print("stats:", stats)
    print("errors:", errs)
    b.close()
