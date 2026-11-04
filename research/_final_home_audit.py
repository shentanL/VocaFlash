# -*- coding: utf-8 -*-
"""最终审计：首页主任务按钮 = deep_link（非摆设），单词数字真实"""
import sys, io, asyncio, json, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1500})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:150]))
        # 已诊断 L5 阅读：主任务按钮应为 deep_link 直达阅读
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({
          diagnostic_done: true, stage_id: 5, quests_in_stage: 0, score_est: 100,
          total_quests: 8, last_quest_date: '' }))""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(2000)
        href = await page.get_attribute("#startStage", "href")
        print("L5 主任务按钮 href:", href)
        assert "section=0" in href, "主任务按钮未用 deep_link！"
        # 点击 -> 应直接进入阅读会话
        await page.click("#startStage")
        await page.wait_for_timeout(3000)
        body = await page.inner_text("body")
        in_read = "退出" in body and "阅读原文" in body
        print("点击后直达阅读会话:", in_read)
        # 单词数字与后端一致
        due = json.load(urllib.request.urlopen("http://127.0.0.1:8300/api/stats/due", timeout=10))
        dk = due["decks"][0]
        supply = await page.goto("http://127.0.0.1:8300/")  # 回首页
        await page.wait_for_timeout(2000)
        st = await page.inner_text(".word-supply")
        print("单词卡:", st.replace(chr(10), " ")[:100])
        print("后端 复习", dk["due"], "新", dk["new"], "-> 卡内显示 min(复习,10) min(新,5)")
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
