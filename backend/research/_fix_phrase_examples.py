# -*- coding: utf-8 -*-
"""修复固定搭配例句: 过滤"模板复读"伪例句 + 对空例句短语用 DeepSeek 生成真实语境双语例句。
输出 phrase_examples_final.json: {phrase: [{en, cn}, ...]}
"""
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

yd = json.loads((DATA / "phrase_examples_yd.json").read_text(encoding="utf-8"))
hc = json.loads((DATA / "phrase_examples_core500.json").read_text(encoding="utf-8"))
core = json.loads((DATA / "phrase_core500.json").read_text(encoding="utf-8"))


def norm(s):
    s = s.lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z']", " ", s)
    return set(s.split())


def is_fake(phrase, en, cn=""):
    # 1) 例句词 ⊆ 短语词 = 模板复读
    if norm(en) <= norm(phrase):
        return True
    # 2) 含词性占位符(adj/adv/n/pron/v 等) = 模板
    if re.search(r"\b(adj\.?|adv\.?|n\.?|pron\.?|v\.?|prep\.?|conj\.?|num\.?|art\.?)\b", en, re.I):
        return True
    # 3) 中文是释义性文本("意为/表示/指")而非例句翻译
    if re.match(r"^(意为|表示|指|意思是|即)", (cn or "").strip()):
        return True
    return False


def merge(ph):
    exs, seen = [], set()
    for src in (yd.get(ph, {}), hc.get(ph, {})):
        if not isinstance(src, dict):
            continue
        for e in src.get("examples", []):
            en = (e.get("en") or "").strip()
            cn = (e.get("cn") or "").strip()
            if not en or not cn or is_fake(ph, en, cn):
                continue
            if en not in seen:
                seen.add(en)
                exs.append({"en": en, "cn": cn})
    return exs[:5]


def ai_examples(ph, meaning):
    prompt = (
        "你是英语例句编写专家。为固定搭配「" + ph + "」(" + meaning + ")写 3 个真实地道的英文例句, 每个配中文翻译。\n"
        "要求: 真实语境(有具体主语/宾语/场景, 如学生、工作、日常); 严禁复读短语模板本身; 严禁用 sb/sth/to do sth 等占位符; "
        "每个例句 5-15 个单词, 覆盖该搭配不同义项。\n"
        '只输出严格 JSON 数组: [{"en": "...", "cn": "..."}, {"en": "...", "cn": "..."}, {"en": "...", "cn": "..."}]'
    )
    r = httpx.post("https://api.deepseek.com/chat/completions", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}, json={
        "model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 600, "temperature": 0.7}, timeout=40)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", text, re.S)
    data = json.loads(m.group(0))
    return [{"en": x.get("en", ""), "cn": x.get("cn", "")} for x in data[:3]]


final = {}
empty_ph = []
for it in core:
    ph = it["phrase"]
    exs = merge(ph)
    if not exs:
        empty_ph.append(ph)
    final[ph] = exs

print(f"合并后例句空的短语 {len(empty_ph)} 条")
for ph in empty_ph:
    for attempt in range(3):
        try:
            final[ph] = ai_examples(ph, next((x['meaning'] for x in core if x['phrase'] == ph), ""))
            break
        except Exception as e:
            if attempt == 2:
                print(f"  AI 失败 {ph}: {str(e)[:60]}")
            else:
                time.sleep(2)

json.dump(final, open(DATA / "phrase_examples_final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n_ok = sum(1 for v in final.values() if v)
print(f"最终: {n_ok}/{len(final)} 有例句")
