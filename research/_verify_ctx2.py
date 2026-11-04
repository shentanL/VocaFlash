# -*- coding: utf-8 -*-
"""验证：完形答错带原文 + 手动录入带大题干 + 拍照批量带大题干"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        await page.goto("http://127.0.0.1:8300/practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        # 完形答错
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(600)
        await page.click("#secZone .quick-card >> nth=6")  # 完形
        await page.wait_for_timeout(1500)
        await page.click("#optList .opt >> nth=0")  # 36 空答 A（答案是 A 则换）
        await page.wait_for_timeout(1800)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text())[:40] if fb else ""
        print("完形作答:", fbt.replace(chr(10), " "))
        # 若答对了就下一题再错
        if "答对了" in fbt:
            await page.click("#nextBtn"); await page.wait_for_timeout(800)
            await page.click("#optList .opt >> nth=1")
            await page.wait_for_timeout(1800)
        await page.goto("http://127.0.0.1:8300/wrongs", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        ctx = await page.query_selector_all(".ctx-toggle")
        print("错题本大题干按钮数:", len(ctx))
        # 手动录入带大题干
        await page.click("text=手动录入")
        await page.wait_for_timeout(600)
        await page.fill("#mCtx", "Passage: The quick brown fox jumps over the lazy dog. It is a classic sentence.")
        await page.fill("#mQ", "What does the passage mention?")
        await page.fill("#mA", "A")
        await page.fill("#mC", "阅读理解·四选一")
        await page.click("#mSave")
        await page.wait_for_timeout(1200)
        await page.wait_for_timeout(800)
        ctx2 = await page.query_selector_all(".ctx-toggle")
        print("手动录入后按钮数:", len(ctx2))
        # 展开验证内容
        if ctx2:
            await ctx2[0].click()
            await page.wait_for_timeout(400)
            b = await page.query_selector_all(".ctx-body")
            if b:
                print("手动录入大题干:", (await b[0].inner_text())[:60])
        await page.screenshot(path="research/_ctx_check2.png")
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")

asyncio.run(main())
