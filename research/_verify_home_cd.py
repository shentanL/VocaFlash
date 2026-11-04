# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1500})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(2000)
        body = await page.inner_text("body")
        # 顺序：倒计时 -> 主任务 -> 单词
        cd = await page.query_selector(".cd-banner")
        hero = await page.query_selector(".path-hero")
        supply = await page.query_selector(".word-supply")
        if cd and hero and supply:
            ys = await page.evaluate("""() => {
              const a = document.querySelector('.cd-banner').getBoundingClientRect().top + scrollY;
              const b = document.querySelector('.path-hero').getBoundingClientRect().top + scrollY;
              const c = document.querySelector('.word-supply').getBoundingClientRect().top + scrollY;
              return [a, b, c];
            }""")
            print("顺序 y:", [round(y) for y in ys], "| 倒计时<主任务<单词:", ys[0] < ys[1] < ys[2])
        # 主任务文案不抢：倒计时是小字，主任务是大按钮
        print("主任务标题:", "从 46 分到 146 分" in body)
        print("倒计时存在:", bool(cd))
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")

asyncio.run(main())
