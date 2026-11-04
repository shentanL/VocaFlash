# -*- coding: utf-8 -*-
"""最终验证：2025 完整卷 10 个小节全部可启动、可作答；抽查 2017/2024 卷"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        cards = await page.query_selector_all("#examList .quick-card")
        print("试卷列表:", len(cards), "套")
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(800)
        secs = await page.query_selector_all("#secZone .quick-card")
        total_secs = len(secs)
        print("2025 完整卷小节:", total_secs, "个")
        for i in range(total_secs):
            # 重新进卷（quit 后列表被清）
            await page.click("#examList .quick-card >> nth=0")
            await page.wait_for_timeout(600)
            await page.click(f"#secZone .quick-card >> nth={i}")
            await page.wait_for_timeout(1000)
            has_pool = len(await page.query_selector_all(".pool-opt")) > 0
            has_opts = len(await page.query_selector_all("#optList .opt")) > 0
            has_reveal = bool(await page.query_selector("#revealBtn"))
            blanks = len(await page.query_selector_all(".passage-blank"))
            print(f"  小节{i}: pool={has_pool} opts={has_opts} reveal={has_reveal} blanks={blanks}")
            # 若可作答则答第一题
            if has_pool or has_opts:
                sel = ".pool-opt" if has_pool else "#optList .opt"
                await page.click(sel + " >> nth=0")
                await page.wait_for_timeout(1500)
                fb = await page.query_selector("#fbZone")
                fbt = (await fb.inner_text())[:40] if fb else ""
                print(f"    反馈: {fbt.replace(chr(10), ' ')}")
            await page.click("#quitBtn")
            await page.wait_for_timeout(600)
        # 抽查 2017 阅读
        await page.click("#examList .quick-card >> nth=7")
        await page.wait_for_timeout(800)
        secs17 = await page.query_selector_all("#secZone .quick-card")
        print("2017 完整卷小节:", len(secs17), "个")
        await page.click("#secZone .quick-card >> nth=0")
        await page.wait_for_timeout(1000)
        opts = await page.query_selector_all("#optList .opt")
        print("  2017 阅读选项数:", len(opts))
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(2000)
        fb = await page.query_selector("#fbZone")
        fbtext = (await fb.inner_text())[:60] if fb else ""
        print("  2017 阅读作答反馈:", fbtext.replace(chr(10), " "))
        # 抽查 2024 选词填空
        await page.click("#examList .quick-card >> nth=1")
        await page.wait_for_timeout(800)
        await page.click("#secZone .quick-card >> nth=5")
        await page.wait_for_timeout(1200)
        pool24 = await page.query_selector_all(".pool-opt")
        print("2024 选词填空选项池:", len(pool24), "个")
        await page.screenshot(path="research/_final_check.png")
        await browser.close()
        print("JS错误:", errors[:3] if errors else "无")
        print("结论:", "全部可用 ✔" if not errors else "有错误需修")

asyncio.run(main())
