# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/study", wait_until="networkidle")
    pg.wait_for_timeout(800)
    pg.click("text=热血打字"); pg.wait_for_timeout(500)
    pg.click("#bCamp"); pg.wait_for_timeout(600)
    pg.click('.camp-node[data-n="1"]'); pg.wait_for_timeout(1500)
    # 输出 app 内的文本片段，判断是否进入战斗
    txt = pg.inner_text("#app")[:300]
    print(txt.replace("\n", " | "))
    b.close()
