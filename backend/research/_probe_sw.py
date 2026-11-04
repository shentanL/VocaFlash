# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    sw = pg.evaluate("navigator.serviceWorker ? navigator.serviceWorker.getRegistrations().then(rs => rs.map(r => r.scope)) : 'no-sw-api'")
    print("service workers:", sw)
    # 页面实际加载的 scripts
    scripts = pg.evaluate("Array.from(document.scripts).map(s => s.src)")
    print("scripts:", scripts)
    # 直接在当前页 fetch 并 eval 检查 hlEn 是否可定义
    r = pg.evaluate("""async () => {
      const t = await (await fetch('/static/assets/tutorials.js?v=20260818g')).text();
      // 计算该文件里 hlEn 定义与调用附近的源码片段
      const iDef = t.indexOf('function hlEn');
      const iCall = t.indexOf('hlEn(c.en, c.hl)');
      return { iDef, iCall, defBefore: t.slice(iDef-40, iDef+20), callBefore: t.slice(iCall-60, iCall+40) };
    }""")
    print(r)
    b.close()
