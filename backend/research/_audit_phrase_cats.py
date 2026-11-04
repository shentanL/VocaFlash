# -*- coding: utf-8 -*-
"""AI 全量审查短语分类(浙江专升本教学口径), 找出所有分类错误。"""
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

z = json.loads((BASE / "app" / "data" / "zsb_phrases.json").read_text(encoding="utf-8"))

CATS = ("动词短语(动词+介词/副词), 副词短语(整体作状语), 介词短语(介词+宾语), "
        "复杂介词(短语作介词接宾语), be+形+介词(be+形容词+介词), 固定句式(固定句型), "
        "关联短语(逻辑连接词), 数量短语, 动词+sb+to do, 只接to do, 只接doing, to doing易混, 使役/感官动词")

def judge(batch):
    items = "\n".join(f"{it['phrase']} | 当前:{it['cat']} | {it['meaning']}" for it in batch)
    prompt = (
        "你是英语语法分类专家。判断下列英语短语的分类是否准确(浙江专升本教学口径)。\n"
        "分类体系: " + CATS + "\n\n"
        "对每个短语, 若当前分类准确输出 \"OK\", 不准确输出正确分类名(必须从分类体系里选一个)。\n"
        "注意: be+形容词+介词(如 be opposed to / be aware of)应归「be+形+介词」; "
        "无动词的状语短语(如 face to face / first of all)应归「副词短语」; "
        "动词+名词的动宾搭配(如 play the piano / catch a cold)可归「动词短语」。\n\n"
        "短语列表:\n" + items + "\n\n"
        '只输出严格 JSON 数组: [{"p": "短语", "cat": "OK"或正确分类}, ...], 顺序与输入一致。'
    )
    r = httpx.post("https://api.deepseek.com/chat/completions", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={
        "model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2500, "temperature": 0.1}, timeout=90)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", text, re.S)
    return json.loads(m.group(0))

result = {}
for i in range(0, len(z), 40):
    batch = z[i:i + 40]
    for attempt in range(3):
        try:
            for item in judge(batch):
                result[item["p"].strip()] = item["cat"].strip()
            break
        except Exception as e:
            if attempt == 2:
                print(f"批 {i//40} 失败: {str(e)[:60]}")
            else:
                time.sleep(3)
    print(f"批 {i//40+1}/{(len(z)+39)//40} 完成", flush=True)

json.dump(result, open(BASE / "app" / "data" / "phrase_cat_audit.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
# 分类错误的
wrong = {p: c for p, c in result.items() if c != "OK"}
print(f"\n分类错误 {len(wrong)} 条:")
for p, c in wrong.items():
    cur = next((it['cat'] for it in z if it['phrase'] == p), "?")
    print(f"  {p:28s} {cur} -> {c}")
