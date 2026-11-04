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
        await page.wait_for_timeout(1200)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(700)
        # 七选五（小节4）答对
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1200)
        await page.click(".pool-opt >> nth=1")  # B 正确答案
        await page.wait_for_timeout(2000)
        fb = await page.query_selector("#fbZone")
        print("七选五答对反馈:", ((await fb.inner_text())[:40] if fb else "NO").replace(chr(10), " "))
        await page.click("#quitBtn"); await page.wait_for_timeout(600)
        # 选词填空（小节5）答错 -> 进错题本（KeyError 修复验证）
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(700)
        await page.click("#secZone .quick-card >> nth=5")
        await page.wait_for_timeout(1200)
        # 第一题答案 H，故意点 A
        await page.click(".pool-opt >> nth=0")
        await page.wait_for_timeout(2000)
        fb2 = await page.query_selector("#fbZone")
        print("选词答错反馈:", ((await fb2.inner_text())[:60] if fb2 else "NO").replace(chr(10), " "))
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")
        print("结论:", "可用 ✔" if not errors else "有错误")

asyncio.run(main())
