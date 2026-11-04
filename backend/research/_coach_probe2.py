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
    steps = 0
    while steps < 20:
        steps += 1
        pg.wait_for_timeout(180)
        prog = pg.inner_text("#cpText")
        bottom = pg.inner_html("#coachBottom")
        card = pg.inner_html("#coachInner")
        has_go = "coach-go" in bottom
        has_opt = "coach-opt" in card
        has_inp = "produceInpC" in card
        has_fb = "coachFb" in card
        print(f"step{steps} {prog} go={has_go} opt={has_opt} inp={has_inp} fb={has_fb}")
        if has_opt and not has_fb:
            pg.click(".coach-opt[data-k=A]")
            pg.wait_for_timeout(250)
            continue
        if has_go:
            pg.click(".coach-bottom .coach-go")
            continue
        print("STUCK - bottom:", bottom[:200])
        break
    b.close()
