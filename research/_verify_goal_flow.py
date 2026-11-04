# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1280,'height':900})
        # L3 已达标 -> 点打卡 -> quests_in_stage 0->1
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:3,quests_in_stage:0,score_est:75,total_quests:3,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        await p.click('#questDone')
        await p.wait_for_timeout(2500)
        st = await p.evaluate("JSON.parse(localStorage.getItem('vf_path_v2')).quests_in_stage")
        print('L3 达标打卡后 quests_in_stage:', st, '(应为1)')
        # L2 未达标 -> 按钮 disabled，点击无效果
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:2,quests_in_stage:0,score_est:60,total_quests:2,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        btn = await p.query_selector('#questDone')
        disabled = await btn.get_attribute('disabled')
        # 尝试点击
        try:
            await btn.click(timeout=1500)
            clicked = True
        except Exception:
            clicked = False
        st2 = await p.evaluate("JSON.parse(localStorage.getItem('vf_path_v2')).quests_in_stage")
        print('L2 未达标: 按钮disabled=', disabled, '| 强制点击被拦截=', not clicked, '| quests_in_stage 仍=', st2)
        await b.close()

asyncio.run(main())
