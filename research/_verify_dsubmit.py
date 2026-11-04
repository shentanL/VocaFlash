# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1200})
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1800)
        await page.click("#diagBtn")
        await page.wait_for_timeout(900)
        sub = await page.query_selector("#dSubmit")
        print("初始disabled:", await sub.get_attribute("disabled") is not None)
        # 答 5 题后（不全）：应仍 disabled
        for i in range(5):
            await page.click("#dBody .opt >> nth=0")
            await page.wait_for_timeout(300)
            await page.click("#dNext")
            await page.wait_for_timeout(350)
        sub = await page.query_selector("#dSubmit")
        print("答5题后disabled:", await sub.get_attribute("disabled") is not None)
        # 答完剩余 5 题：应解锁
        for i in range(5):
            await page.click("#dBody .opt >> nth=0")
            await page.wait_for_timeout(300)
            nxt = await page.query_selector("#dNext")
            if nxt:
                await nxt.click()
                await page.wait_for_timeout(350)
        await page.wait_for_timeout(600)
        sub = await page.query_selector("#dSubmit")
        disabled = await sub.get_attribute("disabled")
        print("答完10题后disabled:", disabled is not None)
        await page.screenshot(path="research/_dsubmit.png")
        await browser.close()

asyncio.run(main())
