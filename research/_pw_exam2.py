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
        # 打开 2025 官方完整卷（含"官方完整卷"字样）
        await page.click("text=2025年浙江省专升本《英语》真题（官方完整卷")
        await page.wait_for_timeout(1000)
        secs = await page.query_selector_all("#secZone .quick-card")
        print("2025 完整卷小节数:", len(secs))
        assert len(secs) == 10, "完整卷应为 10 个小节"
        # 点七选五（第 5 个小节，index 4）
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1200)
        pool = await page.query_selector_all(".pool-opt")
        print("七选五选项池按钮数:", len(pool))
        assert len(pool) == 7, "七选五选项池应为 7"
        await page.click(".pool-opt >> nth=1")
        await page.wait_for_timeout(1000)
        fb = await page.query_selector("#fbZone")
        fbtext = (await fb.inner_text())[:80] if fb else ""
        print("反馈:", fbtext.replace(chr(10), " "))
        await page.screenshot(path="research/_exam_banked.png")
        await browser.close()
        print("OK: banked 作答验证通过" if not errors else f"页面错误: {errors[:2]}")

asyncio.run(main())
