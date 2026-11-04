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
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({diagnostic_done:true,stage_id:3,quests_in_stage:1,score_est:75,total_quests:4,last_quest_date:''}))""")
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2400)
        info = await p.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if(!el) return null; const b=el.getBoundingClientRect(); return {w:Math.round(b.width),top:Math.round(b.top)}; };
          return {
            stageBadge: r('.stage-badge'),
            title: r('.main-title'),
            why: r('.why-box'),
            quest: r('.home-quest'),
            actions: r('.quest-actions'),
            startBtn: (document.querySelector('#startStage')||{}).getAttribute ? document.querySelector('#startStage').getAttribute('href') : null,
            meta: r('.meta-line'),
            pathNodes: document.querySelectorAll('.home-path .path-node').length,
            curDot: document.querySelectorAll('.home-path .path-node.cur').length,
          };
        }""")
        print('关卡徽章:', info['stageBadge'])
        print('标题:', info['title'])
        print('为什么框:', info['why'])
        print('任务框:', info['quest'])
        print('操作区:', info['actions'], '| 开始按钮href:', info['startBtn'])
        print('进度行:', info['meta'])
        print('路径节点:', info['pathNodes'], '| 当前高亮:', info['curDot'])
        # 颜色验证：主卡金色发光
        px = await p.evaluate("""() => {
          const c = document.querySelector('.path-node.cur .path-dot');
          if(!c) return null; const cs=getComputedStyle(c);
          return {shadow: cs.boxShadow.slice(0,60), border: cs.borderColor, anim: cs.animationName};
        }""")
        print('当前节点样式:', px)
        await p.screenshot(path='research/_home_v2_diag_check.png', full_page=True)
        await b.close()
        print('JS错误:', errors[:4] if errors else '无')

asyncio.run(main())
