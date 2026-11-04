# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        p = await b.new_page(viewport={'width':1280,'height':900})
        await p.emulate_media(reduced_motion='reduce')
        await p.goto('http://127.0.0.1:8300/', wait_until='networkidle')
        await p.evaluate('localStorage.clear()')
        await p.reload(wait_until='networkidle')
        await p.wait_for_timeout(1500)
        vis = await p.evaluate("""() => {
          const el = document.querySelector('.main-panel');
          const cs = getComputedStyle(el);
          return {opacity: cs.opacity, transform: cs.transform, anim: cs.animationName, animDur: cs.animationDuration};
        }""")
        print('reduced-motion 主卡:', vis)
        await b.close()

asyncio.run(main())
