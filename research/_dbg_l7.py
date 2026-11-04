# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1200})
        await page.goto("http://127.0.0.1:8300/practice?tab=exam&source=2025_浙江_官方完整卷&section=8", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        print("页面文本前600:", body[:600].replace(chr(10), " | "))
        print("revealBtn:", bool(await page.query_selector("#revealBtn")))
        stem = await page.query_selector(".q-stem")
        print("题干:", await stem.inner_text() if stem else "NO")
        await browser.close()

asyncio.run(main())
