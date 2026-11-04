# -*- coding: utf-8 -*-
"""精细布局检查：居中/宽度/溢出/路径节点"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1440,'height':900})
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate('localStorage.clear()')
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2400)
        info = await p.evaluate("""() => {
          const q = (s) => { const el = document.querySelector(s); if (!el) return null;
            const r = el.getBoundingClientRect();
            return {w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), left: Math.round(r.left)}; };
          const m = document.querySelector('.main-panel');
          const vw = window.innerWidth;
          return {
            viewport: vw,
            main: q('.main-panel'),
            title: q('.main-title'),
            pathNodes: document.querySelectorAll('.home-path .path-node').length,
            cd: q('.cd-banner'),
            supply: q('.supply-panel'),
            mainCenterOffset: m ? Math.abs((m.getBoundingClientRect().left + m.getBoundingClientRect().width/2) - vw/2) : -1,
            hScroll: document.documentElement.scrollWidth > document.documentElement.clientWidth,
          };
        }""")
        print('视口宽:', info['viewport'])
        print('主卡:', info['main'], '| 主卡中心偏移:', info['mainCenterOffset'], 'px')
        print('标题:', info['title'])
        print('倒计时:', info['cd'])
        print('补给卡:', info['supply'])
        print('路径节点数:', info['pathNodes'])
        print('横向溢出:', info['hScroll'])
        # 主卡视觉细节
        style = await p.evaluate("""() => {
          const el = document.querySelector('.main-panel');
          const cs = getComputedStyle(el);
          return {radius: cs.borderRadius, bg: cs.backgroundImage.slice(0,80), border: cs.border, shadow: cs.boxShadow.slice(0,60)};
        }""")
        print('主卡样式:', style)
        await b.close()

asyncio.run(main())
