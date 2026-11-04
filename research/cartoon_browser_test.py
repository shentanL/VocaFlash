# -*- coding: utf-8 -*-
"""真实浏览器验证：打开 /cartoon -> 播放一集 -> 收下生词 -> 点原声 -> 测点击到出声耗时"""
import json
import time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8300"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    # 埋点：记录每次 play() 调用与 playing 事件时间
    page.add_init_script("""
      window.__plays = [];
      const orig = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function () {
        const t = performance.now();
        const ret = orig.apply(this, arguments);
        const el = this;
        this.addEventListener('playing', function h() {
          window.__plays.push({call: t, playing: performance.now(), src: (el.currentSrc||'').slice(0,80)});
          el.removeEventListener('playing', h);
        });
        return ret;
      };
    """)
    t0 = time.time()
    page.goto(BASE + "/cartoon", wait_until="networkidle", timeout=20000)
    print("page loaded in %.1fs" % (time.time() - t0))

    # 点第一集（adventure_time AT_S01E01）
    page.wait_for_selector(".ep-card", timeout=15000)
    page.locator(".ep-card").first.click()
    print("episode clicked, waiting for player...")
    page.wait_for_selector("#playerZone video", timeout=15000)
    print("video element present")
    # 等 harvest 卡片出现并点"收下本集生词"
    page.wait_for_selector("#harvestBtn", timeout=15000)
    page.locator("#harvestBtn").click()
    print("harvest clicked, waiting for listen buttons...")
    page.wait_for_selector("#harvestCard .hw-listen", timeout=20000)
    page.wait_for_timeout(2500)   # 给 prefetch 一点时间
    n = page.locator("#harvestCard .hw-listen").count()
    print("hw-listen buttons:", n)

    # 记录点击前已缓存到内存的 blob（prefetch 完成后 clipBlob 有值）
    cached = page.evaluate("Object.keys(clipBlob).length")
    print("clipBlob entries after prefetch:", cached)

    # 点第 1 个原声按钮，测耗时
    page.evaluate("window.__plays = []")
    t1 = time.perf_counter()
    page.locator("#harvestCard .hw-listen").nth(0).click()
    page.wait_for_function("window.__plays.length > 0", timeout=8000)
    plays = page.evaluate("window.__plays")
    dt = time.perf_counter() - t1
    if plays:
        call_to_playing = plays[0]["playing"] - plays[0]["call"]
        print(f"CLICK->PLAY() call: {dt*1000:.0f} ms, play()->playing: {call_to_playing:.0f} ms")
    else:
        print("NO PLAY EVENT (audio failed!)")

    # 再点第 1 个（这次应命中内存 blob，几乎 0 延迟）
    page.evaluate("window.__plays = []")
    t2 = time.perf_counter()
    page.locator("#harvestCard .hw-listen").nth(0).click()
    page.wait_for_function("window.__plays.length > 0", timeout=5000)
    plays2 = page.evaluate("window.__plays")
    dt2 = time.perf_counter() - t2
    print(f"2nd click (blob): {dt2*1000:.0f} ms, play()->playing: {(plays2[0]['playing']-plays2[0]['call']) if plays2 else 'N/A'} ms")

    # 截图存证
    page.screenshot(path=r"D:\远程传输\VocaFlash\research\cartoon_test.png", full_page=False)
    browser.close()
    print("DONE")