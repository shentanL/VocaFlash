# -*- coding: utf-8 -*-
"""用 DeepSeek 判断"介词短语"类里哪些实为「副词短语」/「复杂介词」(浙江专升本教学口径)。"""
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
prep = [it for it in z if it["cat"] == "介词短语"]

def judge(batch):
    items = "\n".join(f"{it['phrase']}（{it['meaning']}）" for it in batch)
    prompt = (
        "你是英语语法分类专家。判断下列英语短语的分类(浙江专升本英语教学口径), 每个只输出一个分类:\n"
        "- 副词短语: 整体作状语修饰动词/句子, 表时间/方式/程度/频率/逻辑(如 all the time, in fact, on time, as a result)\n"
        "- 复杂介词: 短语整体起介词作用, 后面必须接宾语(如 in addition to, in spite of, with regard to, as a result of)\n"
        "- 介词短语: 介词+宾语, 作定语/状语/表语(如 in danger, in place, out of order)\n\n"
        "短语列表:\n" + items + "\n\n"
        '只输出严格 JSON 数组: [{"p": "短语", "cat": "副词短语"|"复杂介词"|"介词短语"}, ...], 顺序与输入一致。'
    )
    r = httpx.post("https://api.deepseek.com/chat/completions", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={
        "model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 2000, "temperature": 0.2}, timeout=60)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", text, re.S)
    return json.loads(m.group(0))

result = {}
for i in range(0, len(prep), 40):
    batch = prep[i:i + 40]
    for attempt in range(3):
        try:
            for item in judge(batch):
                result[item["p"].strip()] = item["cat"]
            break
        except Exception as e:
            if attempt == 2:
                print(f"批 {i//40} 失败: {str(e)[:60]}")
            else:
                time.sleep(3)
    print(f"批 {i//40+1}/{(len(prep)+39)//40} 完成, 已判 {len(result)}", flush=True)

json.dump(result, open(BASE / "app" / "data" / "phrase_cat_adv.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
from collections import Counter
print("分类结果:", dict(Counter(result.values())))
adv = [p for p, c in result.items() if c == "副词短语"]
print(f"副词短语 {len(adv)} 条:", adv)
