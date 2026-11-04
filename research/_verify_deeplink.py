# -*- coding: utf-8 -*-
"""验证主任务按钮一键直达：L2/L3/L4 点击后是否真的进入任务而不是停在功能首页"""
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

        # L2 核心词：/study?deck=zhuanshengben&mode=normal&auto=1
        await page.goto("http://127.0.0.1:8300/study?deck=zhuanshengben&mode=normal&auto=1", wait_until="networkidle")
        await page.wait_for_timeout(2500)
        body = await page.inner_text("body")
        in_session = "退出" in body or "1 / " in body or await page.query_selector(".session-bar")
        print("L2 自动进入学习会话:", bool(in_session), "| 页面含'退出':", "退出" in body)

        # L3 语法：/tutorials?open=12
        await page.goto("http://127.0.0.1:8300/tutorials?open=12", wait_until="networkidle")
        await page.wait_for_timeout(2500)
        body = await page.inner_text("body")
        opened = "非谓语" in body or "to do" in body or "doing" in body
        print("L3 直达非谓语教程:", opened, "| 页面片段:", body[:120].replace(chr(10), " "))

        # L4 词组：/vocab?tab=phrases
        await page.goto("http://127.0.0.1:8300/vocab?tab=phrases", wait_until="networkidle")
        await page.wait_for_timeout(2000)
        body = await page.inner_text("body")
        print("L4 词组tab:", "词组" in body, "| 片段:", body[:120].replace(chr(10), " "))
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
