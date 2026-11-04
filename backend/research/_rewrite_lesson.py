# -*- coding: utf-8 -*-
"""教程教材级重写生成器 v2(2026-09 大洗牌 · 全面细讲版)。

流程(每篇 6 次请求):
  1. plan:    AI 输出"必讲小节规划"(穷尽该考点同类语法点, 12-30 节) → <id>_plan.json
  2. b1/b2/b3: 按 plan 分段逐节精讲(rule 200-450 字 + 2-4 例句), 不允许跳过/合并
  3. a:       导学(hook/model/formula, 教材级定义)
  4. c:       pitfalls/mistakes/wrap(错误分析 + 系统收束)
用法:
  python research/_rewrite_lesson.py --id 2 [--force]
  python research/_rewrite_lesson.py --all
  python research/_rewrite_lesson.py --merge --id N | --merge-all
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "app" / "data"
OUT = BASE / "research" / "tut_new"
URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"
SPLIT = 4   # micro 分几批精讲


def load_key():
    for p in (BASE / ".env", BASE.parent / ".env"):
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                ln = ln.strip()
                if ln.startswith("DEEPSEEK_API_KEY="):
                    return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("DEEPSEEK_API_KEY", "")


KEY = load_key()
assert KEY, "缺 DEEPSEEK_API_KEY"

SYS = ("你是英语语法教材主编, 面向浙江专升本英语考试。文风标准: 术语规范(统一教材术语, 如"
       "「一般现在时/现在完成时」)、定义严谨、例句地道完整、说明客观书面。禁止口语语气词"
       "(你/我/是不是/坑/秒懂/超好用)、禁止表情网络梗、禁止练习式口语互动。语法事实必须准确。"
       "核心要求: 【全面性】同一类语法点必须分节穷尽覆盖, 各子类单独成节细讲, 严禁多个"
       "语法点挤在一节里一带而过; 每节讲解要细(构成→用法→标志→注意), 不只列条框。")

SEG_REQ = {
    "a": "输出导学部分, 严格 JSON(不要其它文字):\n"
         "{\"hook\": {\"story\": \"严谨定义式导学(90-160字): 先给该语法范畴的准确定义与本质\", "
         "\"from\": \"一个可引发思考的规范例句或对比(附中文)\", \"promise\": \"本篇学习目标(学到什么, 能做什么)\"},\n"
         " \"model\": {\"analogy\": \"体系定位(60-110字): 该考点在整个语法体系的位置与作用, 书面化\", "
         "\"skeleton\": \"结构骨架或分类总览(条目式, 覆盖本篇全部大类)\", "
         "\"mnemonic\": \"判定方法/使用要点(程序式, 非押韵口诀)\"},\n"
         " \"formula\": \"全篇核心公式(一行, 用符号表达式)\"}",
    "b": "以下是该篇【必讲小节规划】中的第 {lo}-{hi} 节(共 {total} 节)。请按规划逐节精讲, "
         "严格 JSON(不要其它文字):\n"
         "{{\"micro\": [{{\"t\": \"节标题(与规划一致, 可微调措辞但不得换主题)\", "
         "\"rule\": \"本节细讲(220-450字): 构成(含公式/例句结构) → 用法分类 → 典型标志词 → 注意事项/例外, 教材书面语, 必须细讲不缩写\", "
         "\"examples\": [{{\"en\": \"规范完整例句(真题风格)\", \"cn\": \"中文翻译\", \"hl\": [\"考点词/关键结构\"], \"note\": \"为何用此形式(25-45字)\"}} ]}}]}}\n"
         "要求: 每节 2-4 条例句覆盖本节各用法; 【只输出规划中的这 {n} 节, 每节都要输出, 不得省略或与其它节合并】。",
    "c": "输出收尾部分, 严格 JSON:\n{\"pitfalls\": [\"常考易错警示(每条 35-80 字, 书面语, 4-6 条)\"],\n"
         "\"mistakes\": [{\"wrong\": \"典型错误句(考生真实高频错误)\", \"right\": \"正确句\", "
         "\"why\": \"错误原因与规则(35-70字)\"}],\n"
         "\"wrap\": {\"summary\": \"系统小结(250-400字): 完整知识框架收束, 覆盖本篇全部大类要点\"}}",
}

OUT.mkdir(exist_ok=True)


def _chat(prompt: str, max_tokens: int) -> str:
    for attempt in range(3):
        try:
            r = httpx.post(URL, headers={"Authorization": f"Bearer {KEY}",
                                         "Content-Type": "application/json"},
                           json={"model": MODEL, "messages": [
                               {"role": "system", "content": SYS},
                               {"role": "user", "content": prompt}],
                                 "max_tokens": max_tokens, "temperature": 0.35},
                           timeout=600)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"    retry: {str(e)[:90]}")
            time.sleep(4)
    return ""


def extract_json(text: str):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def load_tuts():
    return json.loads((DATA / "grammar_tutorials.json").read_text(encoding="utf-8"))


def feed_for(cat: str) -> str:
    p = BASE / "research" / "gemu_feeds" / f"{cat}.txt"
    if p.exists():
        return p.read_text(encoding="utf-8")[:26000]
    return ""


def gen_plan(tut: dict, force: bool = False) -> list | None:
    fp = OUT / f"{tut['id']}_plan.json"
    if fp.exists() and not force:
        return json.loads(fp.read_text(encoding="utf-8"))["topics"]
    feed = feed_for(tut.get("category", ""))
    old_titles = [m["t"] for m in (tut["teach"].get("micro") or [])]
    prompt = (f"【篇目】{tut['title']}\n【考点分类】{tut.get('category')}\n"
              f"【现有小节(参考起点, 规划可保留可拆分扩展)】{json.dumps(old_titles, ensure_ascii=False)}\n"
              + (f"【参考讲义(用于确认覆盖点)】\n{feed[:14000]}\n" if feed else "")
              + "【任务】为这篇专升本语法教程规划【必讲小节清单】。要求:\n"
                "1. 全面穷尽: 该语法范畴下的每一个子类都单独成节(如句子种类篇: 陈述句的肯定与否定/疑问句四类各一节/感叹句 what 与 how 各一节/祈使句各结构分节; "
                "时态篇每时态独立 1-2 节; 虚拟语气按 if 型/名词性从句虚拟/wish 等全分类)。\n"
                "2. 每节标题=一个明确语法点, 12-30 节。\n"
                "3. 与本文档其余篇不冲突(重复考点点到为止, 主攻本篇定位)。\n"
                "输出严格 JSON: {\"topics\": [{\"t\": \"节标题\", \"kw\": \"该节必须讲到的关键词(逗号分隔, 3-8 个, 用于核对覆盖)\"}]}")
    text = _chat(prompt, 6000)
    data = extract_json(text or "")
    topics = (data or {}).get("topics")
    if not isinstance(topics, list) or not topics:
        print(f"  plan 失败")
        return None
    topics = topics[:32]
    fp.write_text(json.dumps({"topics": topics}, ensure_ascii=False), encoding="utf-8")
    print(f"  plan: {len(topics)} 节")
    return topics


def gen_micro_batch(tut: dict, plan: list, lo: int, hi: int) -> list | None:
    batch = plan[lo:hi]
    if not batch:
        return []
    feed = feed_for(tut.get("category", ""))
    parts = [f"【篇目】{tut['title']}\n【考点分类】{tut.get('category')}"]
    if feed:
        parts.append(f"【参考讲义(供提炼规则与例句, 需按教材规范重写, 不照抄长段)】\n{feed}")
    req = SEG_REQ["b"].format(lo=lo + 1, hi=hi, total=len(plan), n=len(batch))
    plan_str = "\n".join(f"{lo + i + 1}. {b['t']} —— 须讲: {b.get('kw', '')}" for i, b in enumerate(batch))
    parts.append(f"【本节规划】\n{plan_str}\n{req}")
    text = _chat("\n\n".join(parts), 9000)
    data = extract_json(text or "")
    micros = (data or {}).get("micro")
    if not isinstance(micros, list):
        print(f"  b 批 {lo + 1}-{hi}: JSON 失败")
        return None
    if len(micros) != len(batch):          # 硬校验: 每节都要输出
        print(f"  b 批 {lo + 1}-{hi}: 节数 {len(micros)} != 规划 {len(batch)}, 重试")
        return None
    return micros


def rewrite_one(tid: int, force: bool = False) -> bool:
    tut = next((t for t in load_tuts()["tutorials"] if t["id"] == tid), None)
    if tut is None:
        print(f"无 id={tid}")
        return False
    print(f"===== id={tid} {tut['title'][:34]} =====", flush=True)
    # 1) plan
    plan = gen_plan(tut, force)
    if not plan:
        return False
    # 2) a / b1..bn / c
    steps = ["a"] + [f"b{i}" for i in range(1, SPLIT + 1)] + ["c"]
    for seg in steps:
        fp = OUT / f"{tid}_{seg}.json"
        if fp.exists() and not force:
            print(f"  {seg}: 已有, 跳过", flush=True)
            continue
        t0 = time.time()
        if seg == "a":
            prompt = (f"【篇目】{tut['title']}\n【考点分类】{tut.get('category')}\n"
                      f"【小节规划】{json.dumps([p['t'] for p in plan], ensure_ascii=False)}\n"
                      f"{SEG_REQ['a']}")
            text = _chat(prompt, 2600)
            data = extract_json(text or "")
            if not data or not data.get("hook") or not data.get("model"):
                print(f"  a: 失败")
                continue
        elif seg == "c":
            prompt = (f"【篇目】{tut['title']}\n【小节规划】{json.dumps([p['t'] for p in plan], ensure_ascii=False)}\n"
                      "【输出要求】只输出一个 JSON 对象, 禁止任何 markdown 标题/围栏/解释文字。\n" + SEG_REQ["c"])
            data = None
            for _try in range(3):
                text = _chat(prompt, 6000)
                data = extract_json(text or "")
                if data and isinstance(data.get("mistakes"), list) and isinstance(data.get("pitfalls"), list):
                    break
                data = None
                print(f"  c: 重试 {_try + 1}", flush=True)
            if data is None:
                print(f"  c: 失败")
                continue
        else:  # b1..bn
            n = len(plan)
            size = (n + SPLIT - 1) // SPLIT
            idx = int(seg[1:]) - 1
            lo, hi = idx * size, min(n, (idx + 1) * size)
            if lo >= n:
                data = {"micro": []}
            else:
                micros = None
                for _try in range(3):          # 长批 JSON 失败自动重试
                    micros = gen_micro_batch(tut, plan, lo, hi)
                    if micros is not None:
                        break
                if micros is None:
                    continue
                data = {"micro": micros}
        fp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        n2 = len(data.get("micro", []))
        print(f"  {seg}: OK ({n2} 节 | {time.time()-t0:.0f}s)", flush=True)
    ok = all((OUT / f"{tid}_{seg}.json").exists() for seg in steps)
    if not ok:
        print(f"id={tid}: 有段缺失, 重跑可续")
    return ok


def merge(tid: int):
    tuts = load_tuts()
    tut = next((t for t in tuts["tutorials"] if t["id"] == tid), None)
    if tut is None:
        print(f"无 id={tid}")
        return
    try:
        a = json.loads((OUT / f"{tid}_a.json").read_text(encoding="utf-8"))
        c = json.loads((OUT / f"{tid}_c.json").read_text(encoding="utf-8"))
        plan = json.loads((OUT / f"{tid}_plan.json").read_text(encoding="utf-8"))["topics"]
    except FileNotFoundError as e:
        print(f"id={tid}: 缺段 {e.filename.split('/')[-1]}, 跳过")
        return
    micros = []
    for i in range(1, SPLIT + 1):
        fp = OUT / f"{tid}_b{i}.json"
        if fp.exists():
            micros += json.loads(fp.read_text(encoding="utf-8")).get("micro", [])
    teach = tut["teach"]
    teach["hook"] = a["hook"]
    teach["model"] = a["model"]
    if a.get("formula"):
        tut["formula"] = a["formula"]
    if micros:
        teach["micro"] = micros
    teach["wrap"] = c.get("wrap") or teach.get("wrap")
    tut["pitfalls"] = c.get("pitfalls") or tut.get("pitfalls", [])
    tut["mistakes"] = c.get("mistakes") or tut.get("mistakes", [])
    exn = sum(len(m.get("examples", [])) for m in micros)
    nplan = len(plan)
    cov = len(micros) / nplan if nplan else 1
    teach["est_minutes"] = max(8, min(50, round(exn / 3.2)))
    bak = DATA / "grammar_tutorials.json.bak_v3"
    if not bak.exists():
        (DATA / "grammar_tutorials.json").replace(bak)
        print(f"原数据已备份: {bak.name}")
    (DATA / "grammar_tutorials.json").write_text(
        json.dumps(tuts, ensure_ascii=False), encoding="utf-8")
    print(f"id={tid} 合并: 规划 {nplan} 节 → 实际 {len(micros)} 节(覆盖 {cov*100:.0f}%) | 例句 {exn} 条")


if __name__ == "__main__":
    args = sys.argv[1:]
    force = "--force" in args
    if "--merge-all" in args:
        for t in load_tuts()["tutorials"]:
            merge(t["id"])
        print("全量合并完成")
    elif "--merge" in args:
        merge(int(args[args.index("--merge") + 1]))
    elif "--all" in args:
        for t in load_tuts()["tutorials"]:
            rewrite_one(t["id"], force)
        print("全量生成结束")
    else:
        rewrite_one(int(args[args.index("--id") + 1]) if "--id" in args else 2, force)
