# -*- coding: utf-8 -*-
import sys, io, asyncio, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1500})
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        # 模拟已诊断：写 vf_path_v2
        await page.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({
          diagnostic_done: true, stage_id: 3, quests_in_stage: 1, score_est: 75,
          total_quests: 4, last_quest_date: '' }))""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(2000)
        body = await page.inner_text("body")
        print("=== 已诊断用户(L3语法) 首页文本 ===")
        print(body[:1800].replace(chr(10), " | "))
        await page.screenshot(path="research/_home_diag.png", full_page=True)
        await browser.close()

asyncio.run(main())
