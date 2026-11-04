# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(2500)
        body = await page.inner_text("body")
        print("页面文本前 800:", body[:800].replace(chr(10), " | "))
        if errors:
            print("错误:", errors[:5])
        await page.screenshot(path="research/_exam_home.png")
        await browser.close()

asyncio.run(main())
