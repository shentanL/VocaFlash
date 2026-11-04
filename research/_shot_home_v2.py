# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1440,'height':1800})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)[:200]))
        p.on('console', lambda m: errors.append(m.text[:150]) if m.type=='error' else None)
        # 未诊断
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate('localStorage.clear()')
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        await p.screenshot(path='research/_home_v2_new.png', full_page=True)
        body = await p.inner_text('body')
        print('未诊断主任务:', '测一下我的起点' in body, '| 单词卡:', '背单词' in body)
        # 已诊断 L3
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:3,quests_in_stage:1,score_est:75,total_quests:4,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2600)
        await p.screenshot(path='research/_home_v2_diag.png', full_page=True)
        body = await p.inner_text('body')
        print('已诊断L3:', '第 3 关' in body, '| 开始今日任务:', '开始今日任务' in body)
        # 布局顺序检查
        ys = await p.evaluate("""() => {
          const cd = document.querySelector('.cd-banner');
          const main = document.querySelector('.main-panel');
          const sup = document.querySelector('.supply-panel');
          return [cd?cd.getBoundingClientRect().top+scrollY:0, main?main.getBoundingClientRect().top+scrollY:0, sup?sup.getBoundingClientRect().top+scrollY:0];
        }""")
        print('顺序 y:', [round(y) for y in ys], '| 倒计时<主卡<补给:', ys[0] < ys[1] < ys[2])
        await b.close()
        print('JS错误:', errors[:4] if errors else '无')

asyncio.run(main())
