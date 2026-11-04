# -*- coding: utf-8 -*-
"""前端错题本：验证「题目原文/材料」折叠块展开/收起 + 子题干 + 重练"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("console", lambda m: errors.append(m.text[:150]) if m.type == "error" else None)
        await page.goto("http://127.0.0.1:8300/wrongs", wait_until="networkidle")
        await page.wait_for_timeout(1800)
        toggles = await page.query_selector_all(".ctx-toggle")
        print("大题干按钮数:", len(toggles))
        if toggles:
            # 展开第一个
            await toggles[0].click()
            await page.wait_for_timeout(400)
            bodies = await page.query_selector_all(".ctx-body")
            visible = [b for b in bodies if not await b.evaluate("el => el.classList.contains('hidden')")]
            print("展开后可见大题干数:", len(visible))
            if visible:
                print("内容:", (await visible[0].inner_text())[:70])
            # 收起
            await toggles[0].click()
            await page.wait_for_timeout(300)
            bodies2 = await page.query_selector_all(".ctx-body")
            visible2 = [b for b in bodies2 if not await b.evaluate("el => el.classList.contains('hidden')")]
            print("收起后可见数:", len(visible2))
            # 重练按钮
            retrain = await page.query_selector('[data-act="retrain"]')
            print("重练按钮:", bool(retrain))
        await page.screenshot(path="research/_ctx_front.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")

asyncio.run(main())
