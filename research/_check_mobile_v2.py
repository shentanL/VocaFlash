# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':390,'height':844})
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)[:150]))
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate('localStorage.clear()')
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(2400)
        info = await p.evaluate("""() => {
          const r = (s) => { const el = document.querySelector(s); if(!el) return null; const b=el.getBoundingClientRect(); return {w:Math.round(b.width),h:Math.round(b.height)}; };
          return {
            main: r('.main-panel'), title: r('.main-title'), cd: r('.cd-banner'),
            cta: r('.home-cta'), hScroll: document.documentElement.scrollWidth > document.documentElement.clientWidth,
          };
        }""")
        print('移动端主卡:', info['main'])
        print('标题:', info['title'])
        print('倒计时:', info['cd'])
        print('CTA按钮:', info['cta'])
        print('横向溢出:', info['hScroll'])
        # reduced-motion 降级
        await p.emulate_media(reduced_motion='reduce')
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(1500)
        anim = await p.evaluate("getComputedStyle(document.querySelector('.home-reveal')).animationName")
        print('reduced-motion 下动画:', anim)
        await p.screenshot(path='research/_home_mobile_v2.png', full_page=True)
        await b.close()
        print('JS错误:', errors[:3] if errors else '无')

asyncio.run(main())
