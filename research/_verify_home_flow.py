# -*- coding: utf-8 -*-
"""完整流程：新用户 -> 测起点（全选A）-> 首页切换为第1关主任务 -> 打卡推进"""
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
        # 测起点
        await page.click("#diagBtn")
        await page.wait_for_timeout(1000)
        # 10 题全部选 A（第1题 A 正确，其它猜）
        for i in range(10):
            await page.click("#dBody .opt >> nth=0")
            await page.wait_for_timeout(400)
            # 点下一题/完成
            nxt = await page.query_selector("#dNext")
            if nxt:
                await nxt.click()
                await page.wait_for_timeout(400)
        # 最后提交
        await page.click("#dSubmit")
        await page.wait_for_timeout(2500)
        # 弹窗应关闭、页面刷新
        body = await page.inner_text("body")
        has_stage1 = "第 1 关" in body
        has_start = "开始今日任务" in body
        has_diag_btn = bool(await page.query_selector("#diagBtn"))
        print("诊断后首页切为第1关主任务:", has_stage1, "| 开始今日任务:", has_start, "| 测起点按钮消失:", not has_diag_btn)
        # 打卡一次
        qd = await page.query_selector("#questDone")
        if qd:
            await qd.click()
            await page.wait_for_timeout(2000)
            body2 = await page.inner_text("body")
            print("打卡后仍在第1关:", "第 1 关" in body2, "| 进度1/3:", "1 / 3" in body2 or "本关进度 1" in body2)
        await page.screenshot(path="research/_home_v3_flow.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
