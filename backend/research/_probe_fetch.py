# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto("http://127.0.0.1:8300/tutorials", wait_until="networkidle")
    info = pg.evaluate("""async () => {
      const r = await fetch('/static/assets/tutorials.js?v=20260818g');
      const t = await r.text();
      return {
        len: t.length,
        hasFn: t.includes('function hlEn'),
        hasCall: t.includes('hlEn(c.en, c.hl)'),
        first: t.slice(0, 20),
      };
    }""")
    print(info)
    b.close()
