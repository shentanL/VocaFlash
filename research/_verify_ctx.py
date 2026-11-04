# -*- coding: utf-8 -*-
"""端到端验证：真题阅读答错 -> 错题本卡片出现「题目原文/材料」大题干 + 子题干"""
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
        # 清空本地进度，保证干净会话
        await page.goto("http://127.0.0.1:8300/practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        # 真题 -> 2025 完整卷 -> 阅读第1篇 -> 故意答错
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(700)
        await page.click("#secZone .quick-card >> nth=0")
        await page.wait_for_timeout(1500)
        # 找错误选项：第1题正确答案是 C，故意点 A
        opts = await page.query_selector_all("#optList .opt")
        print("阅读选项数:", len(opts))
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(2000)
        fb = await page.query_selector("#fbZone")
        print("作答反馈:", ((await fb.inner_text())[:50] if fb else "NO").replace(chr(10), " "))
        # 去错题本
        await page.goto("http://127.0.0.1:8300/wrongs", wait_until="networkidle")
        await page.wait_for_timeout(1800)
        ctx = await page.query_selector(".ctx-toggle")
        print("大题干折叠按钮存在:", bool(ctx))
        if ctx:
            print("按钮文字:", (await ctx.inner_text()).strip()[:40])
            await ctx.click()
            await page.wait_for_timeout(500)
            body = await page.query_selector(".ctx-body")
            btext = await body.inner_text() if body else ""
            print("大题干内容开头:", btext[:100].replace(chr(10), " "))
            print("大题干包含DeepSeek:", "DeepSeek" in btext or "AI" in btext)
        # 子题干也在
        qtext = await page.query_selector(".wrong-q")
        print("子题干:", (await qtext.inner_text())[:60])
        await page.screenshot(path="research/_ctx_check.png")
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")

asyncio.run(main())
