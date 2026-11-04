# -*- coding: utf-8 -*-
"""例句句子成分标注 v2(2026-09): 全系统句子全量标注(用户拍板: 所有句子都要成分色)。

池: 教程全部例句(不再限简单句) + 词库完整句 + 可选附加源(四级文章句走 --extra json)
并发: 多 worker 调 DeepSeek; 断点续跑; 周期落盘。
用法: python research/_build_sentence_roles.py [--workers N] [--only N] [--extra 文件.json]
"""
import json
import re
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx

BASE = Path(__file__).resolve().parent.parent
OUT_FILE = BASE / "app" / "data" / "sentence_roles.json"
URL = "https://api.deepseek.com/chat/completions"
MODEL = "deepseek-chat"
WORKERS = 4


def load_key():
    for p in (BASE / ".env", BASE.parent / ".env"):
        if p.exists():
            for ln in p.read_text(encoding="utf-8").splitlines():
                ln = ln.strip()
                if ln.startswith("DEEPSEEK_API_KEY="):
                    return ln.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


KEY = load_key()
assert KEY, "缺 DEEPSEEK_API_KEY"

PROMPT = """你是英语语法教学专家。给英文句子标注【句子主干成分】(专升本/四级教学用):

角色(5 类, 每个单词输出一个):
S=主语短语的全部词(含修饰主语的定语词)  V=谓语动词组(助动词/情态/时态助词+主动词全部)
O=宾语短语的全部词(含修饰词; 固定搭配如 listen to / look at / be afraid of / depend on 的介词归 V 组)
P=表语(be/become/remain/stay/turn/grow/look/sound/feel/taste/smell/seem/appear 等系动词后的名词/形容词短语全部词)
Z=其它一切: 状语(副词/时间地点/介词短语)、定语(不在 S/O/P 短语内)、连词、从句引导词、感叹词、标点

语法约定:
1. S 只能是谓语动词之前的名词短语; 谓语动词之后的名词短语一律 O 或 P(be 后), 绝不标 S
2. 名词短语内每个词与该短语同角色(the red book 作主语 → 三词 S)
3. 双宾动词(give/buy/bring/show/tell/send/teach/pass/offer/ask/cost/hand/throw…)的两个宾语都标 O
4. 疑问句/倒装句: do/does/did/have/has/will/would/can/should 等助动词与主动词一起标 V, 主语照常标 S
5. There be 句型: There 标 Z, be 标 V, 其后名词短语标 S
6. make/find/consider/keep/see/hear + 宾语 + 补足语 → 宾语标 O, 补足语标 Z
7. 从句(定语/状语/名词性)内部: 引导词标 Z; 从句内按从句自身主干标(从句主语 S、从句动词 V…)
8. 动名词/不定式作宾语: 短语内动词原形标 V, 其内名词归 O(He admitted making a serious mistake: making 标 V, mistake 标 O)
9. 复合句有多个主谓结构时: 每个小句都按 S/V/O/P 标出, 小句间连接词(and/but/so/when/which…)标 Z
10. don't/it's/wouldn't 等缩写视为一个单词; 标点、引号不输出
11. 【系动词铁律】主语后的 be/is/are/was/were/been 一定标 V; 其后跟的形容词(含比较级 more...than)/名词短语标 P——"than 从句"整块标 Z。介词短语 in/on/at/of/for/with/to/from 修饰名词时整体属 Z, 其中的名词绝不标 V
12. 【主语铁律】长主语(名词 + of 属格/介词短语/所有格's 修饰)中所有名词都标 S(如 "The population of Shanghai" → The: S population: S of: Z Shanghai: S)

示例:
"The teacher gave us an interesting lesson yesterday." → ["S","S","V","O","O","O","O","Z"]
"She was praised by her teacher for her progress." → ["S","V","V","Z","Z","Z","Z","Z"]
"The weather in the south is much warmer than that in the north."
→ ["S","S","Z","Z","V","Z","P","Z","Z","Z","Z","Z"]
"The population of Shanghai is larger than that of any other city in China."
→ ["S","S","Z","S","V","P","Z","Z","Z","Z","Z","Z","Z"]
"What surprised the teacher most was that the student who had failed the exam remained optimistic."
→ ["S","V","O","Z","V","Z","S","S","S","V","Z","V","S","V","P"]

只输出 JSON, 不要解释。
每行句子后面标了【词数 N】, 你必须输出恰好 N 个角色字母, 平铺在同一个数组里(按句子顺序)。
句子:
{sents}"""


def toks(s: str):
    return re.findall(r"[A-Za-z][A-Za-z'-]*", s)


def _chat(prompt: str, max_tokens: int = 8000) -> str:
    for _ in range(5):
        try:
            r = httpx.post(URL, headers={"Authorization": f"Bearer {KEY}",
                                         "Content-Type": "application/json"},
                           json={"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                                 "max_tokens": max_tokens, "temperature": 0.1}, timeout=120)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            time.sleep(3)
    return ""


def annotate_one(s: str):
    for _try in range(5):
        text = _chat(PROMPT.format(sents=f"1. {s}  [词数 {len(toks(s))}]"), 9000)
        if not text:
            return None
        m = re.search(r"\{.*\}", text, re.S) or re.search(r"\[.*\]", text, re.S)
        if not m:
            continue
        try:
            data = json.loads(m.group(0))
        except Exception:
            continue
        tokens = data.get("tokens") if isinstance(data, dict) else data
        if isinstance(tokens, list) and len(tokens) == len(toks(s)):
            return tokens
    return None


def collect_pool(extra_files: list = None) -> list:
    """教程全部例句 + 词库完整句 + --extra 附加句子列表文件(每行一句)。"""
    out, seen = [], set()

    def add(s):
        s = (s or "").strip()
        w = toks(s)
        if not s or s in seen or len(w) < 3 or len(w) > 52:
            return
        if not re.search(r"[.!?][\"']?\s*$", s):
            return                     # 只收完整句(短语/无标点尾跳过)
        seen.add(s)
        out.append(s)

    tuts = json.loads((BASE / "app/data/grammar_tutorials.json").read_text(encoding="utf-8"))["tutorials"]
    for t in tuts:
        for m in ((t.get("teach") or {}).get("micro")) or []:
            for e in m.get("examples") or []:
                add(e.get("en"))
        for sec in t.get("sections") or []:
            for e in sec.get("examples") or []:
                add(e.get("en"))
    c = sqlite3.connect(str(BASE / "vocabflash.db"))
    for (ex,) in c.execute("SELECT example FROM words WHERE example IS NOT NULL"):
        add(ex)
    c.close()
    # word_examples.json 扩展例句(词典/真题/自编 4,224 词 11,879 句)
    try:
        we = json.loads((BASE / "app/data/word_examples.json").read_text(encoding="utf-8"))
        for per in we.values():
            for x in per:
                add(x.get("en"))
    except Exception:
        pass
    for f in extra_files or []:
        for ln in Path(f).read_text(encoding="utf-8").splitlines():
            add(ln.strip())
    return out


def build(only_first: int = 0, workers: int = WORKERS, extra: list = None):
    order = collect_pool(extra)
    if only_first:
        order = order[:only_first]
    done = {}
    if OUT_FILE.exists():
        done = json.loads(OUT_FILE.read_text(encoding="utf-8"))["roles"]
    todo = [s for s in order if s not in done]
    print(f"句子池 {len(order)} | 已完成 {len(done)} | 本次 {len(todo)} | workers={workers}", flush=True)
    lock = threading.Lock()
    t0 = time.time()
    ok = 0

    def save():
        with lock:
            OUT_FILE.write_text(json.dumps({"total": len(done), "roles": done}, ensure_ascii=False), encoding="utf-8")

    if todo:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(annotate_one, s): s for s in todo}
            for i, fut in enumerate(as_completed(futs), 1):
                s = futs[fut]
                roles = fut.result()
                if roles:
                    with lock:
                        done[s] = roles
                        ok += 1
                if i % 50 == 0:
                    with lock:
                        print(f"  {i}/{len(todo)} | 成功 {ok} | 累计 {len(done)} | {time.time()-t0:.0f}s", flush=True)
                        save()
    save()
    print(f"完成 {len(done)} 句 | 输出 {OUT_FILE} | 用时 {(time.time()-t0)/60:.1f} 分钟", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    workers = WORKERS
    only = 0
    extra_files = []
    i = 0
    while i < len(args):
        if args[i] == "--workers":
            workers = int(args[i + 1]); i += 2
        elif args[i] == "--only":
            only = int(args[i + 1]); i += 2
        elif args[i] == "--extra":
            extra_files.append(args[i + 1]); i += 2
        else:
            i += 1
    build(only_first=only, workers=workers, extra=extra_files)
