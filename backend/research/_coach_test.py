# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8300"
OUT = r"D:\远程传输\VocaFlash\backend\research\coach_test"

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + "/tutorials", wait_until="networkidle")
        pg.wait_for_selector(".tut-item", timeout=15000)
        pg.click(".tut-item")
        pg.wait_for_selector("#coachRoot", timeout=15000)
        print("coach auto-launched OK; progress:", pg.inner_text("#cpText"))
        pg.screenshot(path=OUT + "_01_hook.png")
        pg.click(".coach-go")
        pg.wait_for_timeout(400)
        pg.screenshot(path=OUT + "_02_model.png")

        steps = 0
        while steps < 80:
            steps += 1
            pg.wait_for_timeout(150)
            nxt = pg.query_selector(".coach-bottom .coach-go")
            if nxt:
                pg.click(".coach-bottom .coach-go")
                continue
            opts = pg.query_selector_all(".coach-opt")
            if opts:
                print("follow at step", steps, "| q:", pg.inner_text(".coach-q"))
                keys = [o.inner_text() for o in pg.query_selector_all(".coach-opt .o-key")]
                print("option keys:", keys)
                pg.click(".coach-opt[data-k=A]")
                pg.wait_for_timeout(350)
                print("fb:", pg.inner_text("#coachFb")[:90].replace("\n", " | "))
                pg.screenshot(path=OUT + "_03_follow.png")
                pg.click(".coach-bottom .coach-go")
                continue
            inp = pg.query_selector("#produceInpC")
            if inp:
                print("produce at step", steps, "| cn:", pg.inner_text(".coach-cn"))
                pg.click("#scaffStruct"); pg.wait_for_timeout(200)
                pg.click("#scaffWords"); pg.wait_for_timeout(200)
                print("scaffold:", pg.inner_text("#scaffOut")[:100].replace("\n", " | "))
                pg.screenshot(path=OUT + "_04_produce.png")
                pg.fill("#produceInpC", "wrong answer test")
                pg.click("#produceGoC")
                pg.wait_for_timeout(350)
                print("produce fb:", pg.inner_text("#coachFb")[:90].replace("\n", " | "))
                pg.click(".coach-bottom .coach-go")
                continue
            if pg.query_selector(".coach-go"):
                pg.click(".coach-go")
                if steps % 10 == 0:
                    print("step", steps, "|", pg.inner_text("#cpText"))
            elif pg.query_selector(".coach-exit"):
                print("no button but coach open at step", steps, "| card:", pg.inner_html("#coachInner")[:120])
                break
            else:
                print("flow ended at step", steps)
                break
            if not pg.query_selector("#coachRoot"):
                print("flow closed at step", steps)
                break

        if pg.query_selector("#coachRoot"):
            pg.wait_for_timeout(300)
            print("wrap stars:", pg.inner_text(".coach-stars") if pg.query_selector(".coach-stars") else "n/a")
            print("wrap title:", pg.inner_text(".cw-title") if pg.query_selector(".cw-title") else "n/a")
            pg.screenshot(path=OUT + "_05_wrap.png")
        print("page errors:", errs)
        b.close()

main()
