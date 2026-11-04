# -*- coding: utf-8 -*-
"""审计首页引导：每个按钮/数字是否真实生效（非摆设）"""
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

        print("=== A. 未诊断状态 ===")
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1800)
        # A1 测起点按钮 -> 弹窗
        await page.click("#diagBtn"); await page.wait_for_timeout(900)
        print("A1 测起点弹窗:", bool(await page.query_selector(".modal-mask")))
        await page.click("#dClose"); await page.wait_for_timeout(400)
        # A2 先逛逛 -> 欢迎面板消失
        await page.click("#welcomeSkip"); await page.wait_for_timeout(500)
        fb = await page.query_selector(".path-hero .fb-panel")
        print("A2 先逛逛后欢迎面板消失:", not fb)
        # A3 刷新后不再出现
        await page.reload(wait_until="networkidle"); await page.wait_for_timeout(1500)
        fb2 = await page.query_selector(".path-hero .fb-panel")
        skip2 = await page.query_selector("#welcomeSkip")
        print("A3 刷新后欢迎不重现:", not fb2 and not skip2)
        # A4 单词补给卡数字与后端一致
        import urllib.request, json as J
        due = J.load(urllib.request.urlopen("http://127.0.0.1:8300/api/stats/due", timeout=10))
        deck = due["decks"][0]
        supply = await page.inner_text(".word-supply")
        print("A4 单词卡文本:", supply.replace(chr(10)," ")[:80])
        print("   后端该词库: 复习", deck["due"], "新", deck["new"])

        print("=== B. 已诊断状态 ===")
        await page.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({
          diagnostic_done: true, stage_id: 2, quests_in_stage: 0, score_est: 60,
          total_quests: 3, last_quest_date: '' }))""")
        await page.reload(wait_until="networkidle"); await page.wait_for_timeout(1800)
        # B1 开始今日任务 -> 跳转目标
        href = await page.get_attribute("#startStage", "href")
        print("B1 开始今日任务 href:", href)
        # B2 打卡 -> localStorage 更新 + 页面刷新
        before = await page.evaluate("JSON.parse(localStorage.getItem('vf_path_v2')).quests_in_stage")
        await page.click("#questDone"); await page.wait_for_timeout(2500)
        after = await page.evaluate("JSON.parse(localStorage.getItem('vf_path_v2')).quests_in_stage")
        print("B2 打卡后 quests_in_stage:", before, "->", after)
        await browser.close()
        print("JS错误:", errors[:5] if errors else "无")

asyncio.run(main())
