# -*- coding: utf-8 -*-
"""AI 讲解服务（DeepSeek）：单词/语法/错题的 ADHD 友好讲解。

- Key: 环境变量 DEEPSEEK_API_KEY（backend/.env 配置，运行时加载）
- 缓存: 内存 LRU（同内容不重复调用，省 token）
- 降级: API 失败时返回本地词库兜底信息（不中断功能）
- ADHD 设计: 讲解短小、要点式、带生活化例句和记忆联想
"""
import json
import os
import re
import threading
import time
from collections import OrderedDict
from typing import Optional

import httpx

_MODEL = "deepseek-chat"
_URL = "https://api.deepseek.com/chat/completions"
_TIMEOUT = 30

# 讲解 Prompt（ADHD 友好：短句、要点、生活化、可记忆）
_WORD_PROMPT = """你是英语老师，用中文给一个 ADHD 学习者讲解单词「{word}」，要求：
1. 先用一句话说清楚意思（配音标）
2. 给 1 个最常用的生活化中文记忆方法（谐音/联想/拆词根）
3. 给 1 个超短例句（8 词以内）+ 中文
4. 控制在 100 字以内，用短句，不要长篇大论
格式：意思：... / 记忆：... / 例句：..."""

_GRAMMAR_PROMPT = """你是英语老师，用中文给一个 ADHD 学习者讲解语法点「{topic}」（上下文：{context}），要求：
1. 先用大白话一句话说清规则
2. 给 1 个生活化例句 + 中文（越日常越好，比如吃饭/打游戏/刷手机）
3. 给 1 句记忆口诀或联想
4. 控制在 120 字以内，短句，别啰嗦
格式：规则：... / 例句：... / 口诀：..."""


_TRANSLATE_PROMPT = """你是英语老师，把下面这句动漫台词翻译成自然的中文（口语化、符合角色语气）：
{text}
只输出中文翻译，不要解释、不要加引号。"""

_WRONG_PROMPT = """你是英语老师，用中文给一个 ADHD 学习者讲解这道错题：
题目：{question}
选项：{options}
你的答案：{your_answer}
正确答案：{correct_answer}
要求：
1. 一句话说清为什么正确答案是对的
2. 一句话说清你选的为什么错（或为什么容易选错）
3. 给 1 个记忆要点
4. 控制在 120 字以内，短句
格式：为什么对：... / 为什么错：... / 记忆：..."""



_CLASSIFY_PROMPT = """你是浙江专升本英语命题老师。下面是拍照识别出来的题目（OCR 可能有少量小错误，请宽容理解）。对每一道题做两件事：
1. 题型分类：从下面完整类别里选最贴近的一个，只能选一个：
【语法词汇小题】从句·名词性 / 从句·定语 / 从句·状语 / 虚拟语气 / 时态语态 / 非谓语动词 / 词义辨析 / 固定搭配 / 介词连词 / 形容词副词 / 代词 / 情态动词 / 主谓一致 / 倒装强调 / 情景交际 / 词汇拼写
【整篇题型】阅读理解·四选一 / 阅读理解·七选五 / 选词填空·十五选十 / 完形填空 / 篇章问答 / 翻译·英译汉 / 翻译·汉译英 / 写作
2. 判定正确答案：选择题给选项字母（如 A）；填空题/翻译/篇章问答直接给应填的词或句子；完形填空、选词填空按题目编号分别给每个空的答案；写作题给"（自拟）"。
只输出一个 JSON 数组，不要任何其他文字，格式：[{{"no":1,"category":"从句·名词性","answer":"A","reason":"不超过12个字的一句话理由"}}]
{context}
题目：
{items}"""


_ESSAY_PROMPT = """你是浙江专升本英语作文阅卷老师，用中文给一个基础薄弱的学生批改作文。按以下评分标准打分：
评分维度（各25分，共100分）：
1. 内容完整性：是否切题、覆盖提纲要点
2. 语言准确性：语法、拼写、词汇搭配错误
3. 结构条理性：分段清晰、逻辑连贯、有衔接词
4. 高级表达：是否用了从句、倒装、高级词汇等加分项
题目/提纲：{prompt}
学生作文：{essay}
请严格按这个格式输出（不要长篇大论）：
得分：X/100
分项：内容X/25 语言X/25 结构X/25 高级X/25
最大问题：1-2条，用大白话
怎么改：3条具体建议，直接能动手改
改写示范：从作文里挑最差的一句，给出改后版本
控制在280字以内，短句，别啰嗦。"""

_JUDGE_PROMPT = """你是浙江专升本英语阅卷老师。下面这道题**没有官方标准答案**，请判断学生的作答是否成立。

题型：{qtype}
题干：{stem}
选项：{options}
学生作答：{answer}

判定规则：
- correct：意思/语法基本正确，能得分（主观题只要要点齐、语法可读即可；客观题与你的判断一致）
- partial：核心方向对，但缺要点或有局部错误
- wrong：方向错、关键要点缺失、语法严重错误
- unknown：题目信息不足无法判断

只输出 JSON（不要 markdown）：
{{"verdict":"correct|partial|wrong|unknown","reason":"60字内说明依据","suggest":"如果不对，给出更好的答案或要点；对则留空"}}
"""

class _LRU:
    """线程安全 LRU 缓存（容量默认 200）。"""

    def __init__(self, capacity: int = 200):
        self._data: OrderedDict = OrderedDict()
        self._cap = capacity
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[str]:
        with self._lock:
            v = self._data.get(key)
            if v is not None:
                self._data.move_to_end(key)
            return v

    def set(self, key: str, value: str):
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            if len(self._data) > self._cap:
                self._data.popitem(last=False)


class AITutorService:
    def __init__(self):
        self._cache = _LRU()
        self._key = os.environ.get("DEEPSEEK_API_KEY", "")
        self._ok = bool(self._key)
        self._last_fail = 0.0
        self._cooldown = 30   # 调用失败后冷却 30 秒再重试（自愈，不会永久禁用）

    @property
    def configured(self) -> bool:
        return bool(self._key)   # 只看 key 是否配置，不代表当前调用状态

    def _offline(self, reason: str) -> str:
        """AI 不可用的兜底提示：区分「未配置 key」和「网络/服务波动」。"""
        if not self._key:
            return reason + "（AI 未配置：请在 backend/.env 配置 DEEPSEEK_API_KEY）"
        return reason + "（AI 暂时连不上，网络或服务波动，已用本地词库兜底）"

    # ---------- 公开 ----------

    def explain_word(self, word: str, phonetic: str = "", meaning: str = "") -> dict:
        cache_key = f"w:{word}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        prompt = _WORD_PROMPT.format(word=word)
        text = self._chat(prompt)
        if text:
            result = {"kind": "word", "word": word, "explain": text}
            self._cache.set(cache_key, json.dumps(result, ensure_ascii=False))
            return {"source": "ai", **result}
        # 降级：本地词库兜底
        return {"source": "local", "kind": "word", "word": word,
                "explain": self._offline(f"音标 {phonetic}；释义 {meaning}")}

    def explain_grammar(self, topic: str, context: str = "", style: str = "") -> dict:
        # S6 追问风格附加要求(纯展示层外推到 prompt)
        style_extra = {
            "": "",
            "plain": "\n5. 追加需求：这次用最小白的话 + 一个生活比方重讲规则，禁止出现术语名词，120 字内",
            "example": "\n5. 追加需求：这次不讲理论，只给 3 个生活化例句（吃饭/打游戏/刷手机/网购场景）并附中文",
            "compare": "\n5. 追加需求：列出这个语法点最常被混淆的 2-3 个相近点，每个用一句话说清怎么区分，120 字内",
        }
        cache_key = f"g:{topic}:{context[:30]}:{style}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        prompt = _GRAMMAR_PROMPT.format(topic=topic, context=context[:200]) + style_extra.get(style or "", "")
        text = self._chat(prompt)
        if text:
            result = {"kind": "grammar", "topic": topic, "explain": text}
            self._cache.set(cache_key, json.dumps(result, ensure_ascii=False))
            return {"source": "ai", **result}
        return {"source": "local", "kind": "grammar", "topic": topic,
                "explain": self._offline(f"关于「{topic}」的讲解")}

    def judge_answer(self, stem: str, options: dict, answer: str, qtype: str = "") -> dict:
        """无官方答案的题 → AI 判分（2026-11-26 用户要求「无答案就走 AI 自评」）。

        返回 {source, verdict, reason, suggest}；AI 不可用时返回 source=local + unknown，
        由前端提示用户自行对照，绝不伪造判定。
        """
        stem = (stem or "").strip()
        answer = (answer or "").strip()
        if not stem or not answer:
            return {"source": "local", "verdict": "unknown", "reason": "缺少题干或作答内容", "suggest": ""}
        cache_key = f"j:{qtype}:{stem[:60]}:{answer[:60]}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        opts_txt = " ".join(f"{k}.{v}" for k, v in (options or {}).items()) or "（无选项）"
        text = self._chat(_JUDGE_PROMPT.format(qtype=qtype or "未标注", stem=stem[:600],
                                              options=opts_txt[:600], answer=answer[:600]),
                          max_tokens=400, temperature=0.1)
        if text:
            m = re.search(r"\{.*\}", text, re.S)
            try:
                d = json.loads(m.group(0)) if m else None
            except Exception:
                d = None
            if isinstance(d, dict):
                v = str(d.get("verdict", "")).strip().lower()
                if v in ("correct", "partial", "wrong", "unknown"):
                    out = {"verdict": v, "reason": str(d.get("reason", ""))[:200],
                           "suggest": str(d.get("suggest", ""))[:300]}
                    self._cache.set(cache_key, json.dumps(out, ensure_ascii=False))
                    return {"source": "ai", **out}
        return {"source": "local", "verdict": "unknown",
                "reason": "AI 暂时不可用，请对照参考答案/解析自行判断", "suggest": ""}

    def explain_wrong(self, question: str, options: dict, your_answer: str,
                      correct_answer: str) -> dict:
        cache_key = f"x:{question[:60]}:{your_answer}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        opts_txt = " ".join(f"{k}.{v}" for k, v in (options or {}).items())
        prompt = _WRONG_PROMPT.format(question=question[:300], options=opts_txt,
                                      your_answer=your_answer, correct_answer=correct_answer)
        text = self._chat(prompt)
        if text:
            result = {"kind": "wrong", "question": question[:200], "explain": text}
            self._cache.set(cache_key, json.dumps(result, ensure_ascii=False))
            return {"source": "ai", **result}
        return {"source": "local", "kind": "wrong", "question": question[:200],
                "explain": self._offline(f"正确答案 {correct_answer}")}

    def judge_sentence(self, cn: str, en: str, reference: str = "", topic: str = "") -> dict:
        """教程造句引导批改(2026-09): 判句 + 纠错 + 示范。AI 缺失/失败 → 降级对照参考句。"""
        cache_key = f"j:{topic[:12]}:{en.strip().lower()[:60]}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        prompt = (
            "你是专升本英语写作教练。学习者刚学完一个语法点, 按中文提示用英语造句(必须用上刚学的语法点)。\n"
            f"【语法点/考点】{topic or '本课语法点'}\n"
            f"【中文提示(想表达的意思)】{cn}\n"
            f"【学习者写的句子】{en}\n"
            + (f"【参考句(不是唯一答案, 只作示范)】{reference}\n" if reference else "")
            + "判断: ①语法基本正确且用上了考点 → correct=true, 并给一句具体肯定; "
            "②有错 → correct=false, 只指出最关键一处错误并给出正确写法(40字内中文); "
            "③正确但没用上刚学的考点 → correct=false, feedback 提示'句子没错, 但试着用上「"
            + (topic or "本课考点") + "」这个结构'。\n"
            "只输出严格 JSON: {\"correct\": true/false, \"feedback\": \"中文40字内\", \"better\": \"更地道整句或留空\"}"
        )
        text = self._chat(prompt, max_tokens=500)
        if text:
            try:
                m = re.search(r"\{.*\}", text, re.S)
                data = json.loads(m.group(0))
                result = {"kind": "sentence", "correct": bool(data.get("correct")),
                          "feedback": (data.get("feedback") or "")[:120],
                          "better": data.get("better") or ""}
                self._cache.set(cache_key, json.dumps(result, ensure_ascii=False))
                return {"source": "ai", **result}
            except Exception:
                pass
        return {"source": "local", "kind": "sentence", "correct": None,
                "feedback": "AI 暂时不可用——对照参考句自己核对一遍吧",
                "better": "", "reference": reference}

    def translate_sentence(self, text: str) -> str:
        """翻译一句台词为中文（带缓存；失败返回空串）。"""
        key = f"t:{text[:60]}"
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        prompt = _TRANSLATE_PROMPT.format(text=text[:200])
        try:
            out = self._chat(prompt) or ""
            out = out.strip().strip('"').strip()
        except Exception:
            out = ""
        if out:
            self._cache.set(key, out)
        return out


    def structure_text(self, text: str) -> dict:
        """把试卷 OCR 原文结构化成 {context, questions}（DeepSeek）。

        配合 VisionOCR 两阶段：GLM-4V 取文（质量高）→ 本方法结构化（JSON 遵循好）。
        """
        if not text or not self._key:
            return {"context": "", "questions": []}
        prompt = (
            "下面是一份英语试卷 OCR 出来的原文（可能来自多张图，**顺序可能是乱的**）。"
            "请整理成 JSON（只输出 JSON，不要解释、不要 markdown）：\n"
            '{"context":"阅读文章完整原文（若没有文章则为空字符串）",'
            '"questions":[{"no":6,"question":"题干","options":{"A":"","B":"","C":"","D":""}}]}\n'
            "要求：\n"
            "0. **最重要**：多张图的文字顺序可能颠倒，请按文章的逻辑顺序（从开头到结尾）重新排列，"
            "确保 context 是通顺完整的一篇文章，不要出现段落颠倒；\n"
            "1. context 必须是完整文章，从头到尾，不截断、不漏段；\n"
            "2. 题干与选项文字原样保留（可补全明显残缺的单词，但不要改写）；"
            "**不要翻译成中文——原文是英文就保持英文，原文是中文就保持中文**；\n"
            "3. 选项键用 A/B/C/D；填空题无选项给空对象 {}；\n"
            "4. 只输出 JSON。\n\n原文：\n" + text
        )
        out = self._chat(prompt, max_tokens=3000, temperature=0.1)
        obj = self._parse_json_obj(out)
        if not obj:
            return {"context": "", "questions": []}
        ctx = (obj.get("context") or "").strip()
        qs = []
        for it in obj.get("questions") or []:
            if not isinstance(it, dict):
                continue
            q = (it.get("question") or "").strip()
            if not q:
                continue
            opts = it.get("options") or {}
            opts = {str(k).upper(): str(v).strip() for k, v in opts.items()
                    if str(v).strip()} if isinstance(opts, dict) else {}
            qs.append({"no": it.get("no"), "question": q, "options": opts})
        return {"context": ctx, "questions": qs}

    @staticmethod
    def _parse_json_obj(text: str):
        """容错解析模型输出的 JSON 对象（可能带 ```json 包裹或前后杂字）。"""
        if not text:
            return None
        t = text.strip()
        if t.startswith("```"):
            body = t[3:]
            if body.startswith("json"):
                body = body[4:]
            t = body.split("```")[0]
        start, end = t.find("{"), t.rfind("}")
        if start < 0 or end <= start:
            return None
        try:
            return json.loads(t[start:end + 1])
        except Exception:
            return None

    def fix_incomplete(self, text: str) -> str:
        """补全 OCR 残缺(下划线残字)：DeepSeek 根据上下文补全，只补 ____ 处。

        拍糊的照片里部分文字被百度 OCR 误识别成填空下划线(如 two ____s / Ve____ed)，
        用大模型按上下文语义补回正确单词，不改动其他内容。
        """
        if not text or "____" not in text:
            return text
        if not self._key:
            return text
        try:
            prompt = ("下面是 OCR 识别出的英文文章片段，其中部分文字被识别成了下划线(____)或缺字。"
                      "请根据上下文补全这些残缺处，只补残缺的单词，不要改动其他任何内容，"
                      "不要添加或删除句子。直接输出补全后的完整文本，不要任何解释。\n\n" + text)
            out = self._chat(prompt)
            if out and "____" not in out:
                return out.strip()
        except Exception:
            pass
        return text


    def classify_questions(self, items: list[dict]) -> dict:
        """批量识别题型 + 判定正确答案（DeepSeek 一次调用）。

        items: [{"no":1,"question":"...","options":{"A":"..."}}]
        返回: {"source":"ai|local|cache", "items":[{"no","category","answer","reason"}]}
        无 Key / 解析失败时 items 为空，前端回退到题库匹配结果。
        """
        if not items:
            return {"source": "local", "items": []}
        cache_key = "c:" + json.dumps([{k: it.get(k) for k in ("no", "question", "options")}
                                       for it in items], ensure_ascii=False)[:1500]
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", "items": json.loads(cached)}
        if not self._key:
            return {"source": "local", "items": []}
        lines = []
        for it in items:
            opts = " ".join(f"{k}.{v}" for k, v in (it.get("options") or {}).items())
            lines.append(f"{it.get('no')}. {it.get('question','')[:120]}  选项: {opts or '（填空题，答案填词）'}")
        # 阅读理解/完形等整篇题：把共享文章传给 AI，否则它只能看到单题题干而误判成单选题
        ctx = ""
        for it in items:
            if it.get("context"):
                ctx = it["context"].strip()
                break
        ctx_block = ("【参考文章】\n" + ctx[:1200]) if ctx else ""
        text = self._chat(_CLASSIFY_PROMPT.format(items="\n".join(lines), context=ctx_block),
                          max_tokens=600)
        parsed = self._parse_classify(text, items)
        if parsed:
            self._cache.set(cache_key, json.dumps(parsed, ensure_ascii=False))
            return {"source": "ai", "items": parsed}
        return {"source": "local", "items": []}

    @staticmethod
    def _parse_classify(text: str, items: list[dict]) -> list[dict]:
        """从 DeepSeek 输出里解析 JSON 数组，按 no 对齐题目。"""
        if not text:
            return []
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
            text = re.sub(r"\n?```$", "", text)
        start, end = text.find("["), text.rfind("]")
        if start < 0 or end <= start:
            return []
        try:
            arr = json.loads(text[start:end + 1])
        except Exception:
            m = re.search(r"\[.*\]", text, re.S)
            if not m:
                return []
            try:
                arr = json.loads(m.group(0))
            except Exception:
                return []
        if not isinstance(arr, list):
            return []
        by_no = {}
        for it in items:
            by_no[it.get("no")] = it
        out = []
        _CAT_RULES = [
            # 语法词汇小题（按特异性从高到低）
            ("表语从句", "从句·名词性"), ("宾语从句", "从句·名词性"),
            ("主语从句", "从句·名词性"), ("同位语从句", "从句·名词性"),
            ("名词性从句", "从句·名词性"),
            ("定语从句", "从句·定语"), ("状语从句", "从句·状语"),
            ("虚拟语气", "虚拟语气"), ("非谓语", "非谓语动词"),
            ("时态", "时态语态"), ("语态", "时态语态"),
            ("固定搭配", "固定搭配"), ("词义辨析", "词义辨析"),
            ("介词", "介词连词"), ("连词", "介词连词"),
            ("形容词", "形容词副词"), ("副词", "形容词副词"),
            ("代词", "代词"), ("情态动词", "情态动词"),
            ("主谓一致", "主谓一致"), ("倒装", "倒装强调"), ("强调", "倒装强调"),
            ("情景交际", "情景交际"), ("词汇拼写", "词汇拼写"),
            # 整篇题型（浙江专升本考纲）
            ("七选五", "阅读理解·七选五"), ("阅读理解", "阅读理解·四选一"),
            ("选词填空", "选词填空·十五选十"), ("十五选十", "选词填空·十五选十"),
            ("完形填空", "完形填空"), ("篇章问答", "篇章问答"),
            ("汉译英", "翻译·汉译英"), ("英译汉", "翻译·英译汉"),
            ("翻译", "翻译·英译汉"), ("写作", "写作"),
        ]

        def _norm_cat(c):
            for key, val in _CAT_RULES:
                if key in c:
                    return val
            return c

        for row in arr:
            if not isinstance(row, dict):
                continue
            no = row.get("no")
            try:
                no = int(no)
            except (TypeError, ValueError):
                no = None
            answer = str(row.get("answer") or "").strip()
            category = _norm_cat(str(row.get("category") or "").strip())
            reason = str(row.get("reason") or "").strip()
            # 选择题答案规范成大写字母
            if answer and answer.upper() in "ABCD":
                answer = answer.upper()
            elif by_no.get(no) and by_no[no].get("options") and answer:
                m = re.search(r"([A-D])", answer)
                if m:
                    answer = m.group(1)
            out.append({"no": no, "category": category, "answer": answer,
                        "reason": reason[:60]})
        return out

    def review_essay(self, essay: str, prompt: str = "") -> dict:
        """作文批改（DeepSeek 阅卷）：内容/语言/结构/高级四维评分 + 改法；无 Key 时本地兜底。"""
        essay = (essay or "").strip()
        if not essay:
            return {"source": "local", "review": "作文不能为空"}
        cache_key = f"e:{prompt[:20]}:{essay[:40]}"
        cached = self._cache.get(cache_key)
        if cached:
            return {"source": "cache", **json.loads(cached)}
        p_text = _ESSAY_PROMPT.format(prompt=(prompt or "（未给题目）")[:200], essay=essay[:1500])
        text = self._chat(p_text)
        if text:
            result = {"kind": "essay", "review": text}
            self._cache.set(cache_key, json.dumps(result, ensure_ascii=False))
            return {"source": "ai", **result}
        words = len(re.findall(r"[A-Za-z]+", essay))
        sents = max(1, len(re.findall(r"[.!?]+", essay)))
        avg = round(words / sents, 1)
        tip = []
        if words < 100:
            tip.append(f"全文字数偏少（{words} 词），专升本作文建议 100-150 词")
        elif words > 200:
            tip.append(f"字数偏多（{words} 词），注意控制篇幅避免跑题")
        if avg < 8:
            tip.append(f"平均每句仅 {avg} 词，句子偏短，尝试用从句/并列句合并表达")
        elif avg > 20:
            tip.append(f"平均每句 {avg} 词，长句偏多，注意断句避免语法错误")
        if not tip:
            tip.append("字数与句长正常；重点自查：主谓一致、时态、冠词、拼写")
        review = "（AI 未连接，先做本地自查）\n" + "\n".join(tip)
        return {"source": "local", "kind": "essay", "review": review}

    # ---------- 内部 ----------

    def _chat(self, prompt: str, max_tokens: int = 400, temperature: float = 0.7) -> str:
        if not self._key:
            return ""
        if not self._ok and time.time() - self._last_fail < self._cooldown:
            return ""   # 冷却期内先走本地兜底，避免持续轰炸
        for attempt in range(2):
            try:
                r = httpx.post(_URL, headers={
                    "Authorization": f"Bearer {self._key}",
                    "Content-Type": "application/json",
                }, json={
                    "model": _MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                }, timeout=_TIMEOUT)
                r.raise_for_status()
                data = r.json()
                self._ok = True
                return data["choices"][0]["message"]["content"].strip()
            except Exception:
                self._ok = False
                self._last_fail = time.time()
                if attempt == 0:
                    time.sleep(0.6)   # 瞬时网络抖动：稍等重试一次
        return ""
