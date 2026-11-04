# -*- coding: utf-8 -*-
"""为核心 500 固定搭配生成「用法说明 + 易混辨析」(DeepSeek, 增量断点续跑)。"""
import json, os, re, time
from pathlib import Path
import httpx

BASE = Path(__file__).resolve().parent.parent
env = BASE / ".env"
if env.exists():
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

KEY = os.environ.get("DEEPSEEK_API_KEY", "")
URL = "https://api.deepseek.com/chat/completions"

core = json.load(open(BASE / "app" / "data" / "phrase_core500.json", encoding="utf-8"))
OUT = BASE / "app" / "data" / "phrase_usage.json"

done = {}
if OUT.exists():
    done = json.load(open(OUT, encoding="utf-8"))

def ask(phrase, meaning):
    prompt = (
        "你是浙江专升本英语资深教师。为固定搭配「" + phrase + "」(" + meaning + ")撰写学习卡背面的详细讲解。\n\n"
        "要求:\n"
        "1. usage(用法说明, 120-180字): 什么语境用、后面接什么成分(名词/动名词/to do/从句)、能否用于被动、正式或口语、常见搭配\n"
        "2. diff(易混辨析, 80-150字): 列出 1-2 个最易混淆的相近搭配, 说清区别(如 make up 与 make up for)\n\n"
        "只输出严格 JSON: {\"usage\": \"...\", \"diff\": \"...\"}"
    )
    r = httpx.post(URL, headers={
        "Authorization": f"Bearer {KEY}",
        "Content-Type": "application/json",
    }, json={
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 600,
        "temperature": 0.7,
    }, timeout=40)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

if not KEY:
    print("无 DEEPSEEK_API_KEY, 退出")
else:
    for i, it in enumerate(core):
        ph = it["phrase"]
        if ph in done:
            continue
        for attempt in range(2):
            try:
                text = ask(ph, it.get("meaning", ""))
                m = re.search(r"\{.*\}", text, re.S)
                data = json.loads(m.group(0))
                done[ph] = {"usage": data.get("usage", ""), "diff": data.get("diff", "")}
                break
            except Exception as e:
                if attempt == 1:
                    done[ph] = {"error": str(e)[:100]}
                else:
                    time.sleep(2)
        if (i + 1) % 10 == 0:
            json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"进度 {len(done)}/{len(core)}", flush=True)
    json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("完成", len(done), flush=True)
