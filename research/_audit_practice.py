# -*- coding: utf-8 -*-
"""练习整体 BUG 审计：语法 + 真题 全路径 Playwright 检查"""
import sys, io, asyncio, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

results = []
def log(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("  ✔ " if ok else "  ✘ ") + name + (" | " + detail if detail else ""))

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append("[pageerror] " + str(e)[:200]))
        page.on("console", lambda m: errors.append("[console:" + m.type + "] " + m.text[:200]) if m.type == "error" else None)
        page.on("response", lambda r: errors.append("[http:" + str(r.status) + "] " + r.url[-60:]) if r.status >= 400 and "/api/" in r.url else None)

        print("=== 1. 真题演练 ===")
        await page.goto("http://127.0.0.1:8300/practice?tab=exam", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        cards = await page.query_selector_all("#examList .quick-card")
        log("试卷列表加载", len(cards) >= 40, f"{len(cards)} 套")
        # 完整卷优先
        first = (await cards[0].inner_text())
        log("完整卷排最前", "完整卷" in first, first[:30].replace(chr(10), " "))

        # --- 阅读（choice）答对 + 下一题 + 上一题 ---
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(700)
        await page.click("#secZone .quick-card >> nth=0")
        await page.wait_for_timeout(1200)
        opts = await page.query_selector_all("#optList .opt")
        log("阅读4选项渲染", len(opts) == 4, f"{len(opts)} 项")
        # 答对：选正确答案（从 DOM 拿不到答案，直接点 A，记录反馈）
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(1500)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text()) if fb else ""
        log("阅读作答反馈出现", "下一题" in fbt or "答对" in fbt or "正确" in fbt, fbt[:40].replace(chr(10), " "))
        nb = await page.query_selector("#nextBtn")
        log("下一题按钮", bool(nb))
        if nb:
            await nb.click()
            await page.wait_for_timeout(1000)
        prev = await page.query_selector("#prevBtn")
        log("上一题按钮(第2题)", bool(prev))
        if prev:
            await prev.click()
            await page.wait_for_timeout(1000)
        log("上一题可回看", bool(await page.query_selector("#optList .opt")))
        await page.click("#quitBtn"); await page.wait_for_timeout(600)

        # --- 七选五（banked）答对 ---
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(600)
        await page.click("#secZone .quick-card >> nth=4")
        await page.wait_for_timeout(1200)
        pool = await page.query_selector_all(".pool-opt")
        log("七选五选项池", len(pool) == 7, f"{len(pool)} 项")
        cur = await page.query_selector_all(".passage-blank.cur")
        log("七选五当前空高亮", len(cur) == 1)
        await page.click(".pool-opt >> nth=1")
        await page.wait_for_timeout(1500)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text()) if fb else ""
        log("七选五作答反馈", bool(fbt), fbt[:40].replace(chr(10), " "))
        await page.click("#quitBtn"); await page.wait_for_timeout(600)

        # --- 完形 空格数 + 高亮 ---
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(600)
        await page.click("#secZone .quick-card >> nth=6")
        await page.wait_for_timeout(1200)
        blanks = await page.query_selector_all(".passage-blank")
        cur = await page.query_selector_all(".passage-blank.cur")
        log("完形20空全识别", len(blanks) == 20, f"{len(blanks)} 空")
        log("完形当前空高亮", len(cur) == 1)
        await page.click("#quitBtn"); await page.wait_for_timeout(600)

        # --- 翻译自评 ---
        await page.click("#examList .quick-card >> nth=0")
        await page.wait_for_timeout(600)
        await page.click("#secZone .quick-card >> nth=8")
        await page.wait_for_timeout(1200)
        reveal = await page.query_selector("#revealBtn")
        log("翻译自评查看答案按钮", bool(reveal))
        if reveal:
            await reveal.click()
            await page.wait_for_timeout(800)
        rate_yes = await page.query_selector("#rateYes")
        log("翻译自评评级按钮", bool(rate_yes))
        if rate_yes:
            await rate_yes.click()
            await page.wait_for_timeout(1200)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text()) if fb else ""
        log("翻译自评反馈", bool(fbt), fbt[:40].replace(chr(10), " "))
        await page.click("#quitBtn"); await page.wait_for_timeout(600)

        print("=== 2. 语法练习 ===")
        await page.click(".tab[data-t=grammar]")
        await page.wait_for_timeout(1200)
        micro = await page.query_selector("#gMicro")
        log("语法入口卡片", bool(micro))
        if micro:
            await micro.click()
            await page.wait_for_timeout(1200)
        gopts = await page.query_selector_all("#optList .opt")
        log("语法micro 5题", len(await page.query_selector_all(".q-stem")) > 0, f"{len(gopts)} 选项/题")
        # 答错（故意点错误选项）看反馈 + 错题本联动
        await page.click("#optList .opt >> nth=0")
        await page.wait_for_timeout(1500)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text()) if fb else ""
        log("语法答错反馈", "正确答案" in fbt or "没" in fbt, fbt[:50].replace(chr(10), " "))
        nb = await page.query_selector("#nextBtn")
        if nb:
            await nb.click(); await page.wait_for_timeout(800)
        # 键盘作答：A 键
        await page.keyboard.press("a")
        await page.wait_for_timeout(1500)
        fb = await page.query_selector("#fbZone")
        fbt = (await fb.inner_text()) if fb else ""
        log("键盘A键作答", bool(fbt), fbt[:30].replace(chr(10), " "))
        # 提示按钮
        hint = await page.query_selector("#hintBtn")
        log("卡壳提示按钮", bool(hint))
        if hint:
            await hint.click(); await page.wait_for_timeout(500)
            log("提示展开", bool(await page.query_selector("#hintPanel:not(.hidden)")))
        await page.click("#quitBtn"); await page.wait_for_timeout(600)

        # 小结测试：答完 micro 全部 5 题
        await page.click("#gMicro")
        await page.wait_for_timeout(1000)
        for i in range(5):
            await page.click("#optList .opt >> nth=0")
            await page.wait_for_timeout(1200)
            nb = await page.query_selector("#nextBtn")
            if nb:
                await nb.click(); await page.wait_for_timeout(700)
            elif i < 4:
                log(f"第{i+1}题后无下一题", False)
                break
        summary = await page.query_selector("#summaryBtn") or await page.query_selector("#againBtn")
        log("完成5题出现小结/再来一组", bool(summary))
        if summary and await page.query_selector("#summaryBtn"):
            await page.click("#summaryBtn"); await page.wait_for_timeout(800)
        log("小结页面渲染", bool(await page.query_selector(".celebrate")) or bool(await page.query_selector("#againBtn")))

        await page.screenshot(path="research/_audit_practice.png")
        await browser.close()

        print("\n=== 汇总 ===")
        fails = [r for r in results if not r[1]]
        print(f"通过 {len(results)-len(fails)}/{len(results)}")
        if errors:
            print("页面/接口错误:")
            for e in errors[:10]:
                print("  ", e)
        if fails:
            print("失败项:")
            for f in fails:
                print("  ", f)
        else:
            print("全部通过 ✔")

asyncio.run(main())
