# -*- coding: utf-8 -*-
"""答错后错题本联动验证：先答错一题 -> 去错题本看是否新增"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        # 清空 localStorage 保证干净
        await page.goto("http://127.0.0.1:8300/practice", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.goto("http://127.0.0.1:8300/practice?tab=grammar", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#gMicro")
        await page.wait_for_timeout(1500)
        # 故意答错：循环直到出现"正确答案"
        wrong_question = None
        for idx in (0, 1, 2, 3):
            await page.click(f"#optList .opt >> nth={idx}")
            await page.wait_for_timeout(1200)
            fb = await page.query_selector("#fbZone")
            fbt = (await fb.inner_text()) if fb else ""
            if "正确答案" in fbt:
                wrong_question = fbt.split("正确答案")[1][:20].replace(chr(10), " ")
                print("答错题干:", fbt[:60].replace(chr(10), " "))
                break
            nb = await page.query_selector("#nextBtn")
            if nb:
                await nb.click(); await page.wait_for_timeout(900)
        # 去错题本
        await page.goto("http://127.0.0.1:8300/wrongs", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        body = await page.inner_text("body")
        has_wrong = "语法" in body and ("本题" in body or "错题" in body or "道" in body)
        print("错题本含语法错题:", has_wrong)
        print("错题本文本片段:", body[:300].replace(chr(10), " | "))
        await browser.close()

asyncio.run(main())
