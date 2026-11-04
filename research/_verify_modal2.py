# -*- coding: utf-8 -*-
"""验证：后端兜底（未达标但强行调用 completeQuest）弹警告窗而非刷新"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1280,'height':900})
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:2,quests_in_stage:0,score_est:60,total_quests:2,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle'); await p.wait_for_timeout(2400)
        # 绕过 disabled 按钮：直接调 Path.completeQuest
        await p.evaluate("""(async () => {
          window.__r = await Path.completeQuest(await Path.stages());
        })()""")
        await p.wait_for_timeout(1500)
        r = await p.evaluate("window.__r")
        print('后端兜底结果:', r)
        # 前端未弹窗（因为 bypass 了 UI），但确认 quests 未变
        st = await p.evaluate("JSON.parse(localStorage.getItem('vf_path_v2')).quests_in_stage")
        print('quests_in_stage 未变:', st, '(应为0)')
        await b.close()

asyncio.run(main())
