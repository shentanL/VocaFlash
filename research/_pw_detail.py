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
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(1000)
        await page.click("#secZone .quick-card >> nth=4")  # 七选五
        await page.wait_for_timeout(1500)
        # passage-blank 高亮检查
        blanks = await page.query_selector_all(".passage-blank")
        cur = await page.query_selector_all(".passage-blank.cur")
        print("passage 空位数:", len(blanks), "| 当前高亮:", len(cur))
        pool = await page.query_selector_all(".pool-opt")
        print("选项池:", len(pool))
        # 作答 B
        await page.click(".pool-opt >> nth=1")
        await page.wait_for_timeout(2500)
        fb = await page.query_selector("#fbZone")
        fbtext = await fb.inner_text() if fb else ""
        print("反馈区:", repr(fbtext[:100]))
        # 下一题按钮存在？
        nb = await page.query_selector("#nextBtn")
        print("下一题按钮:", bool(nb))
        await page.screenshot(path="research/_exam_banked2.png")
        await browser.close()
        print("JS errors:", errors[:3] if errors else "none")

asyncio.run(main())
