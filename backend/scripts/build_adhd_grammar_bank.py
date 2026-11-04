# -*- coding: utf-8 -*-
"""构建 ADHD 化语法题库 → app/data/grammar_bank.json。

流程：
  1. 加载现有 50 题（52jingsai）
  2. 修正答案/选项（真题题源核对）
  3. 统一考点分类 + 补充 提示(hint)/口诀(mnemonic)/难度(difficulty)/关联教程(tutorial_id)
  4. 追加 ADHD 编写的新题（覆盖考纲全部语法点）
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

from adhd_qbank_part1 import Q1
from adhd_qbank_part2 import Q2
from adhd_qbank_part3 import Q3
from adhd_qbank_part4 import Q4
from adhd_qbank_part5 import Q5
from adhd_qbank_part6 import Q6
from adhd_qbank_part7 import Q7

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "app" / "data"
TARGET = OUT / "grammar_bank.json"

# 旧题修正：答案/选项错误（以 52js_17623 真题题源核对）
ANSWER_FIXES = {
    31: "B", 32: "B", 34: "B", 35: "D", 36: "A", 37: "C", 38: "C",
}
# 50 题选项损坏（"DA"/"11-12"），重写选项并给答案
Q50_OPTIONS = {"A": "having made", "B": "to have made", "C": "to make", "D": "making"}

# 旧题统一分类 + ADHD 字段
#  key: 题号 -> (category, difficulty, tutorial_id, hint, mnemonic)
OLD_META = {
1:  ("词汇·短语动词", 2, None, "“解释…的原因”是 account for。", "口诀：account for 解释，on account of 因为。"),
2:  ("词汇·词义辨析", 2, None, "“震惊”是 be amazed at。", "口诀：amazed 震惊，amused 逗乐，admired 敬慕。"),
3:  ("词汇·词义辨析", 1, None, "“音量”是 volume。", "口诀：volume 音量，voice 嗓音，sound 声响。"),
4:  ("词汇·词义辨析", 2, None, "“份额”是 share。", "口诀：a share of the blame 一份责任。"),
5:  ("词汇·固定搭配", 3, None, "“一点也不”是 anything but。", "口诀：anything but 绝不，nothing but 只不过。"),
6:  ("词汇·短语动词", 2, None, "“取代”是 take the place of。", "口诀：take place 发生，take the place of 取代。"),
7:  ("从句·名词性", 3, 15, "there to be 做主语要用 for 引导。", "口诀：For there to be… 做主语。"),
8:  ("从句·名词性", 2, 15, "sign 后的从句解释内容 → 同位语 that。", "口诀：signs/fact/news 后 that 同位语。"),
9:  ("动词·时态", 3, 9, "“躺”的现在分词是 lying。", "口诀：lie-lay-lain 躺；lay-laid-laid 放置。"),
10: ("句式·虚拟", 2, 17, "would rather 后用过去式。", "口诀：would rather + 过去式表虚拟。"),
11: ("动词·非谓语", 2, 12, "to 是介词，后接 doing。", "口诀：objection to doing——介词 to 后 doing。"),
12: ("词汇·固定搭配", 2, None, "“有模糊印象”是 under the impression。", "口诀：under the impression 印象中。"),
13: ("词汇·固定搭配", 2, None, "“每隔一段时间”是 at intervals。", "口诀：at intervals 每隔，at intervals of 每隔…。"),
14: ("词汇·短语动词", 2, None, "“减少（抽烟）”是 cut down。", "口诀：cut down 减少，cut off 切断。"),
15: ("词汇·词义辨析", 2, None, "“闲置的”是 idle。", "口诀：idle 闲置，vacant 空缺，hollow 中空。"),
16: ("词汇·词义辨析", 2, None, "“家用电器”是 appliances。", "口诀：appliances 家电，equipment 设备，facilities 设施。"),
17: ("动词·非谓语", 3, 12, "分词作定语表主动 → facing。", "口诀：the people facing… 面对…的人们。"),
18: ("词法·形副", 2, 5, "“两倍”是 twice as much。", "口诀：twice as much/many 双倍。"),
19: ("句式·强调", 2, 19, "强调 not until 用 that。", "口诀：It was not until…that… 直到…才。"),
20: ("词法·代词", 2, 4, "“其他任何人的”是 anyone else's。", "口诀：anyone else 的属格是 anyone else's。"),
21: ("词汇·短语动词", 2, None, "“照料/处理”是 see to。", "口诀：see to 负责，see off 送行。"),
22: ("词汇·短语动词", 2, None, "“最终成功/进展顺利”是 work out。", "口诀：work out 解决/成功，work off 消除。"),
23: ("词汇·词义辨析", 2, None, "“劳动力短缺”是 shortage。", "口诀：shortage 短缺，vacancy 空缺职位。"),
24: ("词汇·固定搭配", 2, None, "“使…有权”是 entitle sb to。", "口诀：entitle sb to sth 使有权。"),
25: ("词汇·固定搭配", 1, None, "“下定决心”是 make up one's mind。", "口诀：make up one's mind 下定决心。"),
26: ("词汇·短语动词", 2, None, "“免于惩罚/放过”是 let off。", "口诀：let off 放过，let alone 更不用说。"),
27: ("词汇·词义辨析", 3, None, "“抵抗/排斥”是 repel。", "口诀：repel 排斥，compel 强迫。"),
28: ("词法·代词", 2, 4, "指代 a nation 用 one。", "口诀：one 指代同类单数可数名词。"),
29: ("词汇·词义辨析", 2, None, "“舍弃/分别”是 part with。", "口诀：part with 舍弃，divide 划分。"),
30: ("词汇·短语动词", 1, None, "“生效”是 take effect。", "口诀：take effect 生效，take turns 轮流。"),
31: ("动词·时态", 3, 9, "will + be 表示推测，不是将来动作。", "口诀：will be + 时间 = 现在推测，不是将来。"),
32: ("动词·时态", 2, 9, "移动动词进行时表将来。", "口诀：are meeting 按计划即将发生。"),
33: ("动词·时态", 2, 9, "进行时 + continually 表不满。", "口诀：continually + 进行时 = 抱怨。"),
34: ("动词·时态", 3, 9, "wonder 过去时表委婉试探。", "口诀：wondered/wanted 过去时 = 礼貌请求。"),
35: ("动词·时态", 2, 10, "since 1983 → 完成进行时。", "口诀：since + 过去点 → have been doing。"),
36: ("动词·时态", 2, 9, "always + 进行时表不满。", "口诀：always 加进行时 = 不满抱怨。"),
37: ("动词·语态", 3, 11, "be believed to have been 表过去。", "口诀：is believed to have been 据说曾经…。"),
38: ("动词·语态", 3, 11, "was thought to have crashed 表过去。", "口诀：be thought to have done 被认为曾…。"),
39: ("动词·时态", 2, 9, "描述文学作品内容用一般现在时。", "口诀：文学作品内容用一般现在时。"),
40: ("动词·时态", 3, 10, "was to have done 本打算做却没做。", "口诀：was to have done = 本计划落空。"),
41: ("动词·时态", 2, 10, "For some time now → 完成进行时。", "口诀：for some time now 持续到现在。"),
42: ("动词·非谓语", 3, 12, "seems to have been 表过去。", "口诀：seems to have done 似乎曾…。"),
43: ("动词·时态", 2, 10, "预料“将要出现”的问题 → will arise。", "口诀：anticipated…will arise 先见之明。"),
44: ("句式·虚拟", 3, 17, "would have done + but 后接事实。", "口诀：would have 虚拟，but 后说真话。"),
45: ("动词·时态", 2, 10, "was coming 过去将来/过去进行。", "口诀：didn't know he was coming 将要来。"),
46: ("动词·时态", 3, 10, "have been and always will be 并列时态。", "口诀：have been + will be 过去到现在到将来。"),
47: ("动词·时态", 2, 10, "for two days now → 完成进行时。", "口诀：has been missing 持续失踪。"),
48: ("词法·代词", 2, 4, "it is convenient to you 用 it 作主语。", "口诀：convenient 的主语用 it，不用人。"),
49: ("动词·时态", 2, 9, "but 后表此刻 → 现在进行时。", "口诀：is working 此刻正在。"),
50: ("动词·非谓语", 3, 12, "be said to have done 据说已…。", "口诀：is said to have made 据说已经…。"),
}

# 旧题补充译文/解析（21-30 题源未解析出译文）
OLD_TRANS = {
21: ("这位政客说他将关注人民的福祉。", None),
22: ("起初我们遇到困难，但最后一切都很顺利。", None),
23: ("日本的劳动力短缺没有简单的解决办法。", None),
24: ("这张票使你有权在我们新餐厅免费吃一顿。", None),
25: ("我们需要阳光，所以已下定决心今年出国。", None),
26: ("母亲说如果儿子能在晚饭前完成作业，就不让他洗碗了。", None),
27: ("这种材料能防热防潮。", None),
28: ("理解另一个国家的文化习惯，尤其是像美国这样包含许多不同亚文化的国家，是一项复杂的任务。",
    "one 指代前文的 another nation（同类可数名词单数），避免重复：especially one containing…。"),
29: ("为了筹钱，尼古拉阿姨不得不舍弃一些她最珍爱的物品。", None),
30: ("我们校长的新任命从下学期一开始生效。", "take effect 生效；take part 参加；take place 发生；take turns 轮流。"),
}

# 旧题补充解析/译文（真题题源缺失项）
OLD_EXTRA = {
31: ("以下句子都明确表示将来时间，除了____。", "will be home by now 用 will + be 表示对现在的推测，不表示将来动作；其余选项都是将来时间表达。"),
32: ("下列哪句话表达将来的动作？", "We are meeting 用现在进行时表示按计划即将发生的动作，且后接 after the performance 将来时间状语。"),
33: ("如果你不停地用愚蠢的问题打扰我，我怎么能集中注意力？", "进行时与频率副词 continually 连用，表示不满、抱怨的情绪。"),
34: ("“我想和你说句话。”句中过去时指的是____。", "wonder/want/hope 用过去时表示现在，是一种试探性的礼貌请求（tentativeness）。"),
35: ("《美国新闻》自 1983 年以来一直在发布大学排名。", "since 1983 表示动作从过去持续到现在，用现在完成进行时 has been maintaining。"),
36: ("在 They are always calling me by the wrong name 中，现在进行时的功能是什么？", "现在进行时与 always 连用，表示不满、抱怨的语气。"),
37: ("开罗郊外的弯曲金字塔被认为是古埃及第一次尝试建造平滑面金字塔。", "It is believed + 宾语从句（从句为过去时），被动语态用 to have been：is believed to have been。"),
38: ("科学家用声呐绘制了飞机被认为坠毁的海底地形。", "was thought + 宾语从句（过去时），被动结构用 to have crashed。"),
39: ("在莎士比亚的戏剧中，他通过语言让角色活起来。", "描述文学作品的内容用一般现在时：makes。"),
40: ("我本应按计划完成论文，但母亲的病打乱了安排。", "was to have finished 表示“本打算完成却没有完成”。"),
41: ("一段时间以来，世界领导人一直在指出就削减武器达成协议的必要性。", "For some time now 表从过去持续到现在，用现在完成进行时 have been pointing。"),
42: ("“看起来她当时在会议上。”这句话的意思是____。", "It seems that she was there → she seems to have been there（对过去的推断）。"),
43: ("委员会已经预见到道路建设工程中将要出现的问题。", "anticipated 已经预料到“将要出现”的问题，从句用将来时 will arise。"),
44: ("他本可以完成大学学业，但他不得不退学找工作养家。", "would have finished 是虚拟，but 后接事实用一般过去时 had to quit。"),
45: ("詹姆斯刚到，但我昨天才知道他要来。", "didn't know 是过去，he was coming 表“那时将要来”（过去将来/过去进行）。"),
46: ("我一直并且将永远意识到作为公民的道德责任。", "have been（到现在）and always will be（到将来）并列。"),
47: ("杰克已经失踪两天了，我开始担心他的安全。", "for two days now 表持续到现在，用现在完成进行时 has been missing。"),
48: ("方便的时候来看我。", "it is convenient to you：convenient 用 it 作主语；不能用 you are convenient。"),
49: ("怀特先生在一家化工进出口公司工作，但他现在在为另一家公司工作。", "but 后用现在进行时 is working 表此刻正在做的事。"),
50: ("据说约翰逊教授在过去一年里取得了重大进展。", "be said + 不定式：对过去发生的事用 to have made（is said to have made）。"),
}


def main():
    data = json.loads(TARGET.read_text(encoding="utf-8"))
    questions = data["questions"]

    # 1) 修正/补字段：ADHD 字段只处理一次；译文/解析始终补齐（可重复运行）
    for q in questions:
        no = q["no"]
        if q.get("difficulty") is None:
            if no in ANSWER_FIXES:
                q["answer"] = ANSWER_FIXES[no]
            if no == 50:
                q["options"] = Q50_OPTIONS
                q["answer"] = "B"
            cat, diff, tid, hint, mne = OLD_META[no]
            q["category"] = cat
            q["difficulty"] = diff
            q["tutorial_id"] = tid
            q["hint"] = hint
            q["mnemonic"] = mne
        if no in OLD_EXTRA:
            tr, ex = OLD_EXTRA[no]
            if not q.get("translation"):
                q["translation"] = tr
            if not q.get("explanation"):
                q["explanation"] = ex
        if no in OLD_TRANS:
            tr, ex = OLD_TRANS[no]
            if not q.get("translation") and tr:
                q["translation"] = tr
            if not q.get("explanation") and ex:
                q["explanation"] = ex

    # 2) 追加新题（按题干去重，可重复运行）
    existing_texts = {q["question"] for q in questions}
    new_q = [q for q in (Q1 + Q2 + Q3 + Q4 + Q5 + Q6 + Q7) if q["question"] not in existing_texts]
    for q in new_q:
        item = {"source": "VocaFlash ADHD 题库"}
        item.update(q)
        questions.append(item)

    # 3) 重排序号（保持旧题在前、新题在后的稳定顺序）
    for idx, q in enumerate(questions, start=1):
        q["no"] = idx

    target_out = {
        "source": "52jingsai 系列 + VocaFlash ADHD 题库（提示/口诀/难度/教程关联）",
        "questions": questions,
    }
    payload = json.dumps(target_out, ensure_ascii=False, indent=1)
    if TARGET.exists() and TARGET.read_text(encoding="utf-8") == payload:
        print(f"-> {TARGET.name} 内容未变化，跳过")
        return
    backup_dir = OUT / "backup_vocab"
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(TARGET, backup_dir / f"grammar_bank_{stamp}.json")
    TARGET.write_text(payload, encoding="utf-8")

    from collections import Counter
    cats = Counter(q["category"] for q in questions)
    print(f"-> {TARGET.name}: {len(questions)} 题 | 本次新增 {len(new_q)}")
    print(f"   带答案 {sum(1 for q in questions if q['answer'])} | 带解析 {sum(1 for q in questions if q['explanation'])} | 带提示 {sum(1 for q in questions if q.get('hint'))}")
    print("   分类分布:")
    for c, n in sorted(cats.items(), key=lambda x: -x[1]):
        print(f"     {c}: {n}")


if __name__ == "__main__":
    main()
