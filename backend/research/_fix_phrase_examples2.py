# -*- coding: utf-8 -*-
"""修复语义不匹配的例句: 过滤 BAD 例句 + AI 按正确义项重生成。"""
import json, os, re, time
from pathlib import Path
import httpx

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"
env = BASE / ".env"
if env.exists():
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
KEY = os.environ.get("DEEPSEEK_API_KEY", "")

detail = json.loads((DATA / "phrase_detail.json").read_text(encoding="utf-8"))
audit = json.loads((DATA / "phrase_ex_audit.json").read_text(encoding="utf-8"))
bad = [p for p, ok in audit.items() if not ok and p in detail]
print(f"待修复 {len(bad)} 条")

def ai_examples(ph, meaning):
    prompt = (
        "你是英语例句编写专家。为固定搭配「" + ph + "」(" + meaning + ")写 3 个真实地道的英文例句, 每个配中文翻译。\n"
        "铁律: 必须用该搭配的上述含义(义项正确)。严禁用其他义项——例如 answer a letter 是「回信」, 例句必须讲回信, "
        "绝不能写 Answer Sheet(答题卡)。\n"
        "真实语境(有具体主语/宾语); 严禁复读短语模板; 严禁 sb/sth/to do sth 占位符; 每句 5-15 词。\n"
        '只输出严格 JSON 数组: [{"en": "...", "cn": "..."}, ...]'
    )
    r = httpx.post("https://api.deepseek.com/chat/completions", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={
        "model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 600, "temperature": 0.7}, timeout=40)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", text, re.S)
    return [{"en": x.get("en", ""), "cn": x.get("cn", "")} for x in json.loads(m.group(0))[:3]]

for i, ph in enumerate(bad):
    for attempt in range(3):
        try:
            exs = ai_examples(ph, detail[ph]["meaning"])
            if exs:
                detail[ph]["examples"] = exs
            break
        except Exception as e:
            if attempt == 2:
                print(f"  {ph} 失败: {str(e)[:50]}")
            else:
                time.sleep(2)
    if (i + 1) % 20 == 0:
        json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"进度 {i+1}/{len(bad)}", flush=True)

json.dump(detail, open(DATA / "phrase_detail.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("完成, 已修复", len(bad))
