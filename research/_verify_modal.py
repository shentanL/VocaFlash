# -*- coding: utf-8 -*-
"""验证打卡弹窗：达标弹成功窗、关闭原地更新不刷新；未达标弹警告窗"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1280,'height':900})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)[:200]))
        # L3 达标 -> 点打卡 -> 弹成功窗，不刷新
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:3,quests_in_stage:0,score_est:75,total_quests:3,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2400)
        await p.click('#questDone')
        await p.wait_for_timeout(1800)
        modal = await p.query_selector('.quest-modal')
        mtext = (await modal.inner_text())[:60] if modal else 'NO'
        print('L3 达标弹窗:', bool(modal), '| 内容:', mtext.replace(chr(10),' '))
        # 确认弹窗后不刷新（URL 未变、无重新加载）
        url1 = p.url
        await p.click('#qmOk')
        await p.wait_for_timeout(1200)
        url2 = p.url
        # 弹窗关闭后主卡仍在且进度更新为 1/3
        body = await p.inner_text('body')
        prog = '1 / 3' in body or '本关进度 1' in body
        print('关闭弹窗: 未刷新页面=', url1==url2, '| 主卡进度更新=', prog)
        # 今天已打过 -> 再点 -> 弹"今天已打过"
        await p.click('#questDone')
        await p.wait_for_timeout(1500)
        modal2 = await p.query_selector('.quest-modal')
        m2 = (await modal2.inner_text())[:40] if modal2 else 'NO'
        print('重复打卡弹窗:', bool(modal2), '|', m2.replace(chr(10),' '))
        await p.click('#qmOk'); await p.wait_for_timeout(500)
        # L2 未达标 -> 弹警告窗
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:2,quests_in_stage:0,score_est:60,total_quests:2,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle'); await p.wait_for_timeout(2400)
        btn = await p.query_selector('#questDone')
        disabled = await btn.get_attribute('disabled')
        print('L2 未达标按钮 disabled:', disabled)
        await p.screenshot(path='research/_quest_modal.png', full_page=True)
        await b.close()
        print('JS错误:', errors[:4] if errors else '无')

asyncio.run(main())
