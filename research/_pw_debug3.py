# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        logs = []
        page.on("console", lambda m: logs.append(f"[{m.type}] {m.text[:200]}"))
        page.on("response", lambda r: logs.append(f"[{r.status}] {r.url[-80:]}") if "/api/" in r.url else None)
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(800)
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1200)
        await page.click(".pool-opt >> nth=1")
        await page.wait_for_timeout(3000)
        print("=== 日志 ===")
        for l in logs[-20:]:
            print(l)
        fb = await page.query_selector("#fbZone")
        html = await fb.inner_html() if fb else "no fbZone"
        print("=== fbZone html ===")
        print(html[:300])
        await browser.close()

asyncio.run(main())
