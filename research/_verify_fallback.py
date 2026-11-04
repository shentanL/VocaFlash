# -*- coding: utf-8 -*-
"""验证教程失效兜底：?open=99999 应回目录而非卡死"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:150]))
        await page.goto("http://127.0.0.1:8300/tutorials?open=99999", wait_until="networkidle")
        await page.wait_for_timeout(2500)
        body = await page.inner_text("body")
        back_to_list = "目录" in body or "语法教程" in body or "词法" in body
        print("教程失效回目录:", back_to_list, "| 片段:", body[:100].replace(chr(10), " "))
        # 正常 open=12 仍可用
        await page.goto("http://127.0.0.1:8300/tutorials?open=12", wait_until="networkidle")
        await page.wait_for_timeout(2200)
        body2 = await page.inner_text("body")
        print("正常 open=12:", "非谓语" in body2)
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")

asyncio.run(main())
