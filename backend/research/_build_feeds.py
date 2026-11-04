# -*- coding: utf-8 -*-
"""按 28 教程考点从讲义正文检索"教材级喂料"窗口。

策略: 正文(152 行起)按空行粗切块, 每块按关键词打分, 每考点取分数最高的块
直到字数上限。输出 research/gemu_feeds/<category>.txt(供 AI 生成器参考)。

关键词表见 CAT_KW(手工按 28 category 对齐格木内容)。
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
md = (BASE / "research/gemu_grammar.md").read_text(encoding="utf-8")
lines = md.splitlines()
start = next(i for i, ln in enumerate(lines) if re.match(r"^#+\s+第[一二三四五六七八九十]+部分", ln.strip()))
body = "\n".join(lines[start:])

# 正文粗切块: 标题行(带#或中文序号/数字序号)或长度阈值触发切块; 每块 300-2500 字
blocks = []
cur = []
for ln in lines[start:]:
    s = ln.strip().lstrip("> ").strip()
    if not s or re.fullmatch(r"\d{1,4}", s):
        continue
    is_head = bool(re.match(r"^(#{1,4})\s", s)) or bool(re.match(r"^[一二三四五六七八九十]+、", s)) \
        or bool(re.match(r"^\d{1,2}\.\s+[A-Za-z\u4e00-\u9fff]", s))
    if cur and (is_head or sum(len(x) for x in cur) >= 2200):
        blocks.append(" ".join(cur))
        cur = []
    cur.append(s)
if cur:
    blocks.append(" ".join(cur))
blocks = [b for b in blocks if len(b) >= 150]
print(f"正文块数: {len(blocks)}, 平均 {sum(len(b) for b in blocks)//max(1,len(blocks))} 字")

CAT_KW = {
    "词法入门": ["词类", "句子成分", "主语", "谓语", "宾语", "定语", "状语", "名词作主语", "复合谓语", "双宾语"],
    "词法·名词": ["名词的数", "可数名词", "不可数名词", "名词所有格", "名词作", "专有名词", "集合名词", "名词的格"],
    "词法·代词": ["代词", "人称代词", "物主代词", "反身代词", "指示代词", "不定代词", "疑问代词", "关系代词", "it 作"],
    "词法·形副": ["形容词", "副词", "比较级", "最高级", "倍数", "同级比较", "the more"],
    "词法·冠数": ["冠词", "定冠词", "不定冠词", "零冠词", "数词", "基数词", "序数词", "hundred", "million"],
    "词法·介连": ["介词", "连词", "in on at", "介词短语", "并列连词", "关联词", "besides", "except"],
    "词法·语序": ["语序", "定语的位置", "前置定语", "后置定语", "状语的位置", "词序", "限观形龄颜国材"],
    "动词·时态": ["时态", "一般现在时", "一般过去时", "现在进行时", "过去进行时", "现在完成时", "过去完成时", "将来时", "将来完成", "完成进行", "时态考点"],
    "动词·语态": ["被动语态", "语态", "be + 过去分词", "by 短语", "被动结构", "主动表被动"],
    "动词·情态": ["情态动词", "can", "could", "may", "might", "must", "should", "ought", "need", "dare", "shall", "will 表"],
    "动词·分类": ["及物动词", "不及物动词", "系动词", "助动词", "动词的时态语态", "实义动词", "连系动词", "谓语动词"],
    "动词·非谓语": ["非谓语动词", "不定式", "动名词", "现在分词", "过去分词", "非谓语 VS", "不定式作", "分词作", "独立主格"],
    "动词·主谓一致": ["主谓一致", "就近原则", "就远原则", "a number of", "the number of", "everyone", "either", "neither", "as well as"],
    "从句·定语": ["定语从句", "关系代词", "关系副词", "先行词", "限制性定语从句", "非限制性定语从句", "whose", "where", "when", "介词+关系"],
    "从句·名词性": ["名词性从句", "主语从句", "宾语从句", "表语从句", "同位语从句", "that 引导", "what 引导", "whether", "if 引导"],
    "从句·状语": ["状语从句", "时间状语从句", "原因状语从句", "条件状语从句", "让步状语从句", "结果状语从句", "目的状语从句", "地点状语从句", "方式状语"],
    "句式·虚拟": ["虚拟语气", "if 条件句", "wish", "would rather", "as if", "it is time", "含蓄条件", "should have", "had done", "were to"],
    "句式·倒装": ["倒装", "完全倒装", "部分倒装", "否定词开", "only 开", "so 开", "nor", "neither 开", "here", "there 开", "让步倒装"],
    "句式·强调": ["强调句", "It is ... that", "It was ... who", "强调结构", "not ... until 强调"],
    "句式·反意": ["反义疑问句", "反意疑问", "附加疑问", "祈使句反意", "must 反意", "否定反意"],
    "句式·条件": ["条件句", "真实条件句", "if 从句", "unless", "provided", "in case", "as long as"],
    "句式·疑问": ["疑问句", "特殊疑问句", "一般疑问句", "选择疑问句", "反意疑问句", "how 疑问"],
    "句式·引语": ["直接引语", "间接引语", "引语", "said that", "asked", "转述"],
    "句式·句型": ["基本句型", "there be", "主谓宾", "主系表", "双宾语", "复合宾语", "祈使句", "感叹句"],
    "句式·特殊": ["特殊句式", "省略句", "强调句", "倒装句", "感叹句", "it 句型", "there be 句型"],
    "句式·祈使感叹": ["祈使句", "感叹句", "What a", "How 引导"],
}
# 每篇最多喂多少字符
MAX_CHARS = 18000

def score(blk: str, kws) -> int:
    s = 0
    low = blk.lower()
    for k in kws:
        if k in low or k in blk:
            s += 1
    if re.search(r"[A-D][.)、．]\s", blk):      # 选项行降权
        s = max(0, s - 1)
    return s

out_dir = BASE / "research/gemu_feeds"
out_dir.mkdir(exist_ok=True)
stats = []
for cat, kws in CAT_KW.items():
    scored = [(score(b, kws), b) for b in blocks]
    scored.sort(key=lambda x: -x[0])
    feed, n = [], 0
    for sc, b in scored:
        if sc <= 0:
            continue
        if n + len(b) > MAX_CHARS:
            continue
        feed.append(b)
        n += len(b)
        if n >= MAX_CHARS:
            break
    txt = "\n\n".join(feed)
    (out_dir / f"{cat}.txt").write_text(txt, encoding="utf-8")
    stats.append((cat, len(feed), n, scored[0][0] if scored else 0))
    print(f"{cat}: {len(feed)} 块 / {n} 字 (最高分 {scored[0][0] if scored else 0})")
json.dump({"feeds": {c: n for c, _, n, _ in stats}}, open(out_dir / "_meta.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"完成 {len(stats)} 篇喂料 -> research/gemu_feeds/")
