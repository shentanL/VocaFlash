# -*- coding: utf-8 -*-
"""8 个关卡主任务一键直达全验证"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1200})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:150]))
        # 8 关 deep_link 检查：从 API 拿
        import urllib.request, json as J
        stages = J.load(urllib.request.urlopen("http://127.0.0.1:8300/api/path/stages", timeout=10))["stages"]
        print("关卡 deep_link:")
        for s in stages:
            print(f"  L{s['id']} {s['title']}: {s.get('deep_link')}")
        # 逐个打开验证不白屏
        for s in stages:
            dl = s.get("deep_link") or s.get("href")
            if not dl: continue
            await page.goto("http://127.0.0.1:8300" + dl, wait_until="networkidle")
            await page.wait_for_timeout(2200)
            body = await page.inner_text("body")
            blank = len(body.strip()) < 60
            has_err = "加载失败" in body or "Not Found" in body or "404" in body
            print(f"  L{s['id']} {s['title']}: 打开{'✓' if not blank and not has_err else '✗'}{' 404/失败' if has_err else ''}")
        await browser.close()
        print("JS错误:", errors[:5] if errors else "无")

asyncio.run(main())
