# -*- coding: utf-8 -*-
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        logs = []
        page.on("console", lambda m: logs.append(f"[{m.type}] {m.text[:200]}"))
        page.on("response", lambda r: logs.append(f"[{r.status}] {r.url[-70:]}") if "/api/" in r.url else None)
        page.on("pageerror", lambda e: logs.append("[PAGEERROR] " + str(e)[:200]))
        await page.goto("http://127.0.0.1:8300/practice?tab=grammar", wait_until="networkidle")
        await page.wait_for_timeout(1500)
        body = await page.inner_text("body")
        print("页面文本:", body[:300].replace(chr(10), " | "))
        micro = await page.query_selector("#gMicro")
        print("gMicro:", bool(micro))
        if micro:
            await micro.click()
            await page.wait_for_timeout(3000)
        qstem = await page.query_selector(".q-stem")
        print("题干:", (await qstem.inner_text())[:80] if qstem else "NO STEM")
        opts = await page.query_selector_all("#optList .opt")
        print("选项数:", len(opts))
        # 打印整个 app html 关键部分
        html = await page.evaluate("document.getElementById('app').innerHTML")
        print("app html 片段:", html[:800])
        print("=== 日志 ===")
        for l in logs[-15:]:
            print(l)
        await browser.close()

asyncio.run(main())
