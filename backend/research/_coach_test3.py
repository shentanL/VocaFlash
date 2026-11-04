# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    pg.wait_for_selector(".tut-item", timeout=15000)
    pg.click(".tut-item")
    pg.wait_for_selector("#coachRoot", timeout=15000)
    # 走到第一个跟做
    for _ in range(10):
        if pg.query_selector(".coach-opt"):
            break
        pg.click(".coach-bottom .coach-go"); pg.wait_for_timeout(150)
    # 故意点错：选一个不是答案的选项（B/C/D 里第一个非答案的）
    opts = pg.query_selector_all(".coach-opt")
    keys = [o.get_attribute("data-k") for o in opts]
    # 先看答案在哪个 key：A 是答案的概率 1/4；安全做法——点 B，若 B 是答案则点 C
    picked = None
    for k in ["B", "C", "D"]:
        if k in keys:
            picked = k
            break
    pg.click(".coach-opt[data-k=%s]" % picked)
    pg.wait_for_timeout(400)
    fb = pg.inner_text("#coachFb")
    print("=== follow feedback ===")
    print(fb[:200].replace("\n", " | "))
    mis = pg.evaluate("localStorage.getItem('vf_misconceptions')")
    print("misconceptions:", mis)
    # 继续直到完成（全点 A 求对）
    steps = 0
    while steps < 90:
        steps += 1
        pg.wait_for_timeout(110)
        nxt = pg.query_selector(".coach-bottom .coach-go")
        if nxt:
            pg.click(".coach-bottom .coach-go"); continue
        o = pg.query_selector_all(".coach-opt")
        if o:
            pg.click(".coach-opt[data-k=A]"); pg.wait_for_timeout(180)
            pg.click(".coach-bottom .coach-go"); continue
        inp = pg.query_selector("#produceInpC")
        if inp:
            pg.fill("#produceInpC", "wrong x"); pg.click("#produceGoC"); pg.wait_for_timeout(180)
            pg.click(".coach-bottom .coach-go"); continue
        if pg.query_selector(".coach-go"):
            pg.click(".coach-go")
        else:
            break
    pg.wait_for_timeout(700)
    # 检查 wrap 数据面板
    if pg.query_selector(".coach-dash"):
        print("\n=== wrap dash ===")
        print(pg.inner_text(".coach-dash")[:300].replace("\n", " | "))
        pg.screenshot(path=r"D:\远程传输\VocaFlash\backend\research\coach_test_06_dash.png")
    print("\nreview queue:", pg.evaluate("localStorage.getItem('vf_tut_review_1')"))
    print("errors:", errs)
    b.close()
