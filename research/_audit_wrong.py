# -*- coding: utf-8 -*-
"""验证语法答错：反馈显示正确答案 + 自动进错题本"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        logs = []
        page.on("console", lambda m: logs.append(f"[{m.type}] {m.text[:120]}") if m.type == "error" else None)
        page.on("pageerror", lambda e: logs.append("[PAGEERROR] " + str(e)[:150]))
        await page.goto("http://127.0.0.1:8300/practice?tab=grammar", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("#gMicro")
        await page.wait_for_timeout(1500)
        # 读题干和选项，后端 API 拿正确答案，故意答错
        opts = await page.query_selector_all("#optList .opt")
        # 通过 JS 从 session 拿正确答案不可行（前端不存 answer），改用 API 查询
        import urllib.request, json as J
        # 直接从浏览器抓 session 的 source？前端没暴露。改为：点第1个，若对则点第2个
        # 先看反馈是否含"正确答案"（答错时）
        for idx in (0, 1, 2, 3):
            await page.click(f"#optList .opt >> nth={idx}")
            await page.wait_for_timeout(1200)
            fb = await page.query_selector("#fbZone")
            fbt = (await fb.inner_text()) if fb else ""
            if "正确答案" in fbt:
                print("答错选项 index:", idx, "| 反馈:", fbt[:80].replace(chr(10), " "))
                break
            # 若答对则下一题再试
            nb = await page.query_selector("#nextBtn")
            if nb:
                await nb.click(); await page.wait_for_timeout(900)
        else:
            print("5题全答对没碰到答错（题库前5题运气好）— 改用二次会话")
        await page.screenshot(path="research/_audit_wrong.png")
        await browser.close()
        print("JS错误:", logs[:3] if logs else "无")

asyncio.run(main())
