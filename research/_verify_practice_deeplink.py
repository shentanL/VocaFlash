# -*- coding: utf-8 -*-
"""验证真题直达：L5阅读/L6完形/L7翻译 一键进入对应小节"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1200})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)
        base = "http://127.0.0.1:8300/practice?tab=exam&source=2025_浙江_官方完整卷"
        # L5 阅读
        await page.goto(base + "&section=0", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        in_read = "阅读原文" in body or "Passage" in body or "退出" in body
        print("L5 直达阅读:", in_read, "| 含退出:", "退出" in body)
        await page.goto(base + "&section=6", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        blanks = await page.query_selector_all(".passage-blank")
        print("L6 直达完形:", len(blanks) > 0, "| 空格数:", len(blanks))
        await page.goto(base + "&section=8", wait_until="networkidle")
        await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        has_reveal = bool(await page.query_selector("#revealBtn"))
        print("L7 直达翻译:", has_reveal, "| 片段:", body[body.find('汉译英')-10:body.find('汉译英')+30] if '汉译英' in body else 'no')
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
