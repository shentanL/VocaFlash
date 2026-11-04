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
        await page.wait_for_timeout(1800)
        await page.click("#diagBtn")
        await page.wait_for_timeout(1000)
        # 逐题作答：每题选第1个选项，然后点 dNext（最后一题点"完成"后 dSubmit 出现）
        for i in range(10):
            await page.click("#dBody .opt >> nth=0")
            await page.wait_for_timeout(350)
            nxt = await page.query_selector("#dNext")
            if nxt:
                await nxt.click()
                await page.wait_for_timeout(450)
        await page.wait_for_timeout(800)
        sub = await page.query_selector("#dSubmit")
        print("提交按钮出现:", bool(sub), "| disabled:", await sub.get_attribute("disabled") if sub else "n/a")
        if sub:
            await sub.click()
            await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        has_stage1 = "第 1 关" in body
        has_start = "开始今日任务" in body
        has_diag_btn = bool(await page.query_selector("#diagBtn"))
        print("诊断后首页切为第1关主任务:", has_stage1, "| 开始今日任务:", has_start, "| 测起点消失:", not has_diag_btn)
        # 打卡
        qd = await page.query_selector("#questDone")
        if qd:
            await qd.click()
            await page.wait_for_timeout(2000)
            body2 = await page.inner_text("body")
            print("打卡后第1关仍在:", "第 1 关" in body2)
        await page.screenshot(path="research/_home_v3_flow.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
