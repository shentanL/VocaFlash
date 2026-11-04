# -*- coding: utf-8 -*-
"""AI 校验核心 500 短语的例句语义: 例句是否真的用到了该搭配(而非词匹配的错义项)。"""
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

detail = json.loads((BASE / "app" / "data" / "phrase_detail.json").read_text(encoding="utf-8"))
items = [(ph, v) for ph, v in detail.items() if v.get("examples")]

def judge(batch):
    lines = []
    for ph, v in batch:
        exs = " | ".join(e["en"] for e in v["examples"][:3])
        lines.append(f"{ph}（{v['meaning'][:30]}）例句: {exs[:400]}")
    prompt = (
        "你是英语教师。判断下列固定搭配的例句是否「语义匹配」——例句必须真实地用到了该搭配的这个含义"
        "(词性和义项都对)。若例句是别的义项(如 answer a letter 的例句却讲 Answer Sheet 答题卡)则算 BAD。\n\n"
        + "\n".join(lines) + "\n\n"
        '对每个搭配只输出 OK 或 BAD。严格 JSON 数组: [{"p": "搭配", "ok": true/false}, ...], 顺序与输入一致。'
    )
    r = httpx.post("https://api.deepseek.com/chat/completions", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={
        "model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2000, "temperature": 0.1}, timeout=90)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", text, re.S)
    return json.loads(m.group(0))

result = {}
for i in range(0, len(items), 30):
    batch = items[i:i + 30]
    for attempt in range(3):
        try:
            for it in judge(batch):
                result[it["p"].strip()] = it["ok"]
            break
        except Exception as e:
            if attempt == 2:
                print(f"批 {i//30} 失败: {str(e)[:60]}")
            else:
                time.sleep(3)
    print(f"批 {i//30+1}/{(len(items)+29)//30} 完成", flush=True)

json.dump(result, open(BASE / "app" / "data" / "phrase_ex_audit.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
bad = [p for p, ok in result.items() if not ok]
print(f"\n语义不匹配(BAD)例句 {len(bad)} 条:")
print(bad)
