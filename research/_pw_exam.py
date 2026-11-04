# -*- coding: utf-8 -*-
"""playwright 验证：真题页列表 -> 打开 2025 完整卷 -> 七选五 banked 作答"""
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
        await page.wait_for_timeout(1500)
        # 检查试卷列表
        cards = await page.query_selector_all("#examList .quick-card")
        print("试卷列表卡片数:", len(cards))
        assert len(cards) >= 9, "应至少 9 套浙江完整卷"
        # 打开 2025 完整卷
        await page.click("text=2025 年 浙江")
        await page.wait_for_timeout(800)
        secs = await page.query_selector_all("#secZone .quick-card")
        print("小节数:", len(secs))
        # 点七选五
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1000)
        # 检查选项池
        pool = await page.query_selector_all(".pool-opt")
        print("选项池按钮数:", len(pool))
        assert len(pool) == 7, "七选五选项池应为 7"
        # 作答
        await page.click(".pool-opt >> nth=1")  # B
        await page.wait_for_timeout(800)
        fb = await page.query_selector("#fbZone")
        fbtext = await fb.inner_text() if fb else ""
        print("反馈:", fbtext[:60].replace(chr(10), " "))
        # 截图
        await page.screenshot(path="research/_exam_banked.png")
        await browser.close()
        if errors:
            print("页面错误:", errors[:3])
        else:
            print("OK: 真题页 + banked 作答验证通过")

asyncio.run(main())
