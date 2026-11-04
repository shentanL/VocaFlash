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
        await page.wait_for_timeout(1200)
        # 2025 完整卷 -> 完形（第7节 index 6）
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(800)
        await page.click("#secZone .quick-card >> nth=6")
        await page.wait_for_timeout(1500)
        blanks = await page.query_selector_all(".passage-blank")
        cur = await page.query_selector_all(".passage-blank.cur")
        opts = await page.query_selector_all("#optList .opt")
        print("完形: 空格数", len(blanks), "| 当前高亮", len(cur), "| 选项数", len(opts))
        # 作答 A
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(2000)
        fb = await page.query_selector("#fbZone")
        print("完形反馈:", (await fb.inner_text())[:40].replace(chr(10), " "))
        # 下一题
        await page.click("#nextBtn")
        await page.wait_for_timeout(1200)
        cur2 = await page.query_selector_all(".passage-blank.cur")
        print("下一题后高亮数:", len(cur2))
        # 上一题
        await page.click("#prevBtn")
        await page.wait_for_timeout(1200)
        cur3 = await page.query_selector_all(".passage-blank.cur")
        prev = await page.query_selector("#prevBtn")
        print("上一题后高亮数:", len(cur3), "| 上一题按钮存在:", bool(prev))
        await page.screenshot(path="research/_exam_cloze.png")
        await browser.close()
        print("JS errors:", errors[:3] if errors else "none")
        print("OK" if not errors else "HAS ERRORS")

asyncio.run(main())
