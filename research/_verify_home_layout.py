# -*- coding: utf-8 -*-
"""验证首页布局顺序 + 交互 + 诊断弹窗可用"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1500})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("console", lambda m: errors.append(m.text[:150]) if m.type == "error" else None)
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1800)
        # 主任务卡与单词卡顺序：path-hero 在 word-supply 之前
        hero_y = await page.evaluate("document.querySelector('.path-hero').getBoundingClientRect().top + window.scrollY")
        supply_y = await page.evaluate("document.querySelector('.word-supply').getBoundingClientRect().top + window.scrollY")
        print("主任务卡 y:", round(hero_y), "| 单词卡 y:", round(supply_y), "| 顺序正确:", hero_y < supply_y)
        # 点击测起点 -> 诊断弹窗出现
        await page.click("#diagBtn")
        await page.wait_for_timeout(1200)
        modal = await page.query_selector(".modal-mask")
        dbody = await page.query_selector("#dBody")
        print("诊断弹窗出现:", bool(modal), "| 第一题渲染:", bool(dbody))
        qtext = await page.query_selector("#dBody .q-stem")
        print("第一题:", (await qtext.inner_text())[:40] if qtext else "NO")
        # 关闭弹窗
        await page.click("#dClose")
        await page.wait_for_timeout(400)
        print("弹窗可关闭:", not await page.query_selector(".modal-mask"))
        # 打卡按钮存在（已诊断场景另测）
        await page.screenshot(path="research/_home_v1_layout.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
