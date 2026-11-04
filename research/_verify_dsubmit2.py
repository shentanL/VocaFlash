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
        # 答 9 题
        for i in range(9):
            await page.click("#dBody .opt >> nth=0")
            await page.wait_for_timeout(280)
            await page.click("#dNext")
            await page.wait_for_timeout(320)
        # 答第 10 题（不点完成），此时 dSubmit 应解锁
        await page.click("#dBody .opt >> nth=0")
        await page.wait_for_timeout(600)
        sub = await page.query_selector("#dSubmit")
        disabled = await sub.get_attribute("disabled") if sub else "NO ELEMENT"
        print("答完10题(未点完成) dSubmit disabled:", disabled)
        # 用 dSubmit 提交
        if sub and not disabled:
            await sub.click()
            await page.wait_for_timeout(3000)
            body = await page.inner_text("body")
            print("提交后首页:", "第 1 关" in body, "| 开始今日任务:", "开始今日任务" in body)
        await browser.close()

asyncio.run(main())
