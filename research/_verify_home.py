# -*- coding: utf-8 -*-
"""验证首页引导三种状态 + 无JS错误"""
import sys, io, asyncio
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 1500})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on("console", lambda m: errors.append(m.text[:150]) if m.type == "error" else None)

        # 状态1：全新用户（未诊断）
        await page.goto("http://127.0.0.1:8300/", wait_until="networkidle")
        await page.evaluate("localStorage.clear()")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1800)
        body = await page.inner_text("body")
        has_diag = "测一下我的起点" in body
        has_welcome = "这儿没有老师骂你" in body
        has_wordcard = "背单词 · 可选" in body
        has_old_3step = "今天学什么 · 就 3 步" in body
        print("[未诊断] 测起点主任务:", has_diag, "| 欢迎并入:", has_welcome, "| 单词副卡:", has_wordcard, "| 旧3步卡移除:", not has_old_3step)
        # 唯一主 CTA 检查：diagBtn 存在
        print("  主按钮diagBtn:", bool(await page.query_selector("#diagBtn")))
        await page.screenshot(path="research/_home_v1_new.png", full_page=True)

        # 状态2：已诊断 L3 语法
        await page.evaluate("""localStorage.setItem('vf_path_v2', JSON.stringify({
          diagnostic_done: true, stage_id: 3, quests_in_stage: 1, score_est: 75,
          total_quests: 4, last_quest_date: '' }))""")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1800)
        body = await page.inner_text("body")
        has_stage = "第 3 关" in body and "语法骨架" in body
        has_start = "开始今日任务" in body
        has_quest_done = "我完成啦" in body
        has_wordcard2 = "单词补给 · 可选" in body
        # 主 CTA 指向语法 href（/tutorials）
        start_href = await page.get_attribute("#startStage", "href") if await page.query_selector("#startStage") else None
        print("[已诊断L3] 第3关主任务:", has_stage, "| 开始今日任务:", has_start, "| 打卡:", has_quest_done, "| 单词副卡:", has_wordcard2)
        print("  主按钮href:", start_href)
        await page.screenshot(path="research/_home_v2_diag.png", full_page=True)
        await browser.close()
        print("JS错误:", errors[:4] if errors else "无")

asyncio.run(main())
