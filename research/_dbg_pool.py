# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        logs = []
        page.on("console", lambda m: logs.append(f"[{m.type}] {m.text[:150]}"))
        page.on("response", lambda r: logs.append(f"[{r.status}] {r.url[-70:]}") if "/api/" in r.url else None)
        page.on("pageerror", lambda e: logs.append("[PAGEERROR] " + str(e)[:150]))
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(700)
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1500)
        print("选项池数:", len(await page.query_selector_all(".pool-opt")))
        await page.click(".pool-opt >> nth=0")
        await page.wait_for_timeout(3000)
        fb = await page.query_selector("#fbZone")
        fbt = await fb.inner_text() if fb else "NO fbZone"
        print("反馈:", repr(fbt[:80]))
        print("=== 日志尾 ===")
        for l in logs[-15:]:
            print(l)
        await browser.close()

asyncio.run(main())
