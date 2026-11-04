# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1400})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("console", lambda m: errors.append(m.text[:150]) if m.type == "error" else None)
        # 全新用户（清 localStorage）
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(2000)
        body = await page.inner_text("body")
        print("=== 新用户首页文本 ===")
        print(body[:1500].replace(chr(10), " | "))
        # 检查关键引导元素
        checks = ["coach-welcome", "welcomeDiag", "path-hero", "diagBtn", "hero-cta", "route-steps", "cd-banner"]
        for c in checks:
            el = await page.query_selector("." + c if "." not in c else c) if c[0] == "." else await page.query_selector("#" + c)
            if c[0] == ".":
                el = await page.query_selector(c)
            else:
                el = await page.query_selector("#" + c)
            print(f"  [{c}] {'✓' if el else '✗'}")
        await page.screenshot(path="research/_home_new.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:5] if errors else "无")

asyncio.run(main())
