# -*- coding: utf-8 -*-
"""批量抓取核心 500 固定搭配的海词双语例句(每 15 条重建浏览器防连接累积断开, 断点续跑)。"""
import json, os, re, time, tempfile
from urllib.parse import quote
from DrissionPage import ChromiumPage, ChromiumOptions

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = json.load(open(os.path.join(BASE, "app", "data", "phrase_core500.json"), encoding="utf-8"))
OUT = os.path.join(BASE, "app", "data", "phrase_examples_core500.json")

def extract_examples(txt):
    m = re.search(r"例句\s*\n(.*?)(?:词汇搭配|查看更多|相关例句|$)", txt, re.S)
    if not m:
        return []
    lines = [l.strip() for l in m.group(1).split("\n") if l.strip()]
    pairs = []
    i = 0
    while i < len(lines):
        en = lines[i]
        if re.search(r"[\u4e00-\u9fff]", en) or en.startswith("用作") or en in ("例句",):
            i += 1
            continue
        if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9',\.\?\!:;() -]*", en) and i + 1 < len(lines) \
           and re.search(r"[\u4e00-\u9fff]", lines[i + 1]):
            pairs.append({"en": en, "cn": lines[i + 1]})
            i += 2
        else:
            i += 1
    return pairs

done = {}
if os.path.exists(OUT):
    done = json.load(open(OUT, encoding="utf-8"))
    # 清除失败/空条目(重抓)
    for k in list(done):
        v = done[k]
        if (isinstance(v, dict) and "error" in v) or (isinstance(v, list) and len(v) == 0):
            del done[k]
print("重抓剩余:", len(CORE) - len(done), "条", flush=True)

co = ChromiumOptions()
co.set_paths(browser_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
co.headless(False)
co.set_local_port(9251)
co.set_argument("--user-data-dir=" + tempfile.mkdtemp(prefix="hermes-dicbatch2-"))

def new_page():
    return ChromiumPage(co)

p = new_page()
batch = 0
try:
    for i, it in enumerate(CORE):
        ph = it["phrase"]
        if ph in done:
            continue
        url = "https://dict.cn/" + quote(ph)
        txt = None
        for attempt in range(2):
            try:
                p.get(url)
                p.wait.doc_loaded()
                p.wait(2.5)
                txt = p.run_js("return document.body.innerText") or ""
                break
            except Exception as e:
                try:
                    p.quit()
                except Exception:
                    pass
                time.sleep(2)
                p = new_page()
        if txt is None:
            done[ph] = {"error": "连接断开"}
        else:
            done[ph] = extract_examples(txt)
        batch += 1
        if batch >= 15:  # 每 15 条主动重建, 防累积断开
            try:
                p.quit()
            except Exception:
                pass
            time.sleep(2)
            p = new_page()
            batch = 0
        if (i + 1) % 10 == 0:
            json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            ok = sum(1 for v in done.values() if isinstance(v, list) and len(v) > 0)
            print(f"进度 {len(done)}/{len(CORE)} (有例句 {ok})", flush=True)
finally:
    json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for v in done.values() if isinstance(v, list) and len(v) > 0)
    print(f"结束, 共抓 {len(done)} 条, 有例句 {ok}", flush=True)
