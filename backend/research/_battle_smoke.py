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
    # 进热血打字
    pg.wait_for_timeout(800)
    pg.evaluate("document.querySelectorAll('*').length")
    # 找热血打字入口（按钮文本）
    clicked = False
    for sel in ["[data-mode=battle]", "#battleEntry"]:
        if pg.query_selector(sel):
            pg.click(sel); clicked = True; break
    if not clicked:
        # 尝试文本定位
        try:
            pg.click("text=热血打字")
            clicked = True
        except Exception:
            pass
    print("battle entry clicked:", clicked)
    pg.wait_for_timeout(600)
    # 点闯关模式
    try:
        pg.click("#bCamp"); pg.wait_for_timeout(600)
        print("campaign map:", pg.query_selector(".camp-node") is not None)
    except Exception as e:
        print("camp click err:", str(e)[:80])
    # 点第一关
    try:
        pg.click('.camp-node[data-n="1"]')
        pg.wait_for_timeout(1200)
        # 战斗界面应有拼写输入
        print("battle started:", pg.query_selector("#battleZone") is not None or pg.query_selector(".battle-zone") is not None)
        print("hp/score bar:", pg.query_selector(".battle-hud") is not None)
    except Exception as e:
        print("level click err:", str(e)[:80])
    print("errors:", errs)
    b.close()
