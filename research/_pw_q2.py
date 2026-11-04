# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(800)
        await page.click("#secZone .quick-card >> nth=6")
        await page.wait_for_timeout(1500)
        # 第1题作答后点下一题
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(1500)
        await page.click("#nextBtn")
        await page.wait_for_timeout(1500)
        # 第二题（no=37）查看高亮和题干
        stem = await page.query_selector(".q-stem")
        print("题干:", await stem.inner_text())
        blanks = await page.query_selector_all(".passage-blank")
        cur = await page.query_selector_all(".passage-blank.cur")
        print("空格总数:", len(blanks), "| 高亮:", len(cur))
        # 打印第一个 blank 文本
        if blanks:
            print("blank0 text:", await blanks[0].inner_text())
        # 上一题按钮
        prev = await page.query_selector("#prevBtn")
        print("上一题按钮:", bool(prev))
        await browser.close()

asyncio.run(main())
