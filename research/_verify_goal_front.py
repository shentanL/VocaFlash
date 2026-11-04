# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1280,'height':900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)[:200]))
        p.on('console', lambda m: errors.append(m.text[:150]) if m.type=='error' else None)
        # L3 已达标
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:3,quests_in_stage:0,score_est:75,total_quests:3,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        body = await p.inner_text('body')
        btn = await p.query_selector('#questDone')
        btxt = (await btn.inner_text())[:40] if btn else 'NO'
        disabled = await btn.get_attribute('disabled') if btn else 'n/a'
        print('L3 达标: 按钮=', btxt, '| disabled=', disabled)
        print('  进度文本:', '达标' in body, '| 进度条:', bool(await p.query_selector('.goal-bar')))
        await p.screenshot(path='research/_goal_l3.png', full_page=True)
        # L2 未达标
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:2,quests_in_stage:0,score_est:60,total_quests:2,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        body = await p.inner_text('body')
        btn = await p.query_selector('#questDone')
        btxt = (await btn.inner_text())[:50] if btn else 'NO'
        disabled = await btn.get_attribute('disabled') if btn else 'n/a'
        print('L2 未达标: 按钮=', btxt, '| disabled=', disabled)
        await b.close()
        print('JS错误:', errors[:4] if errors else '无')

asyncio.run(main())
