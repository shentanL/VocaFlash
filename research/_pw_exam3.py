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
        cards = await page.query_selector_all("#examList .quick-card")
        first = await cards[0].inner_text()
        print("第一个卡片:", first[:60].replace(chr(10), " "))
        await cards[0].click()
        await page.wait_for_timeout(1200)
        secs = await page.query_selector_all("#secZone .quick-card")
        print("2025 完整卷小节数:", len(secs))
        if len(secs) != 10:
            # 打印小节标题帮助调试
            for s in secs:
                print("  ", (await s.inner_text())[:40].replace(chr(10), " "))
        # 点第 5 个小节（七选五）
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1500)
        pool = await page.query_selector_all(".pool-opt")
        print("七选五选项池按钮数:", len(pool))
        assert len(pool) == 7
        await page.click(".pool-opt >> nth=1")
        await page.wait_for_timeout(1200)
        fb = await page.query_selector("#fbZone")
        fbtext = (await fb.inner_text())[:80] if fb else ""
        print("反馈:", fbtext.replace(chr(10), " "))
        await page.screenshot(path="research/_exam_banked.png")
        await browser.close()
        print("ERRORS:", errors[:3] if errors else "none")

asyncio.run(main())
