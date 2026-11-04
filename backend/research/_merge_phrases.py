# -*- coding: utf-8 -*-
"""上网搜集的专升本固定搭配合并进 zsb_phrases.json(去重)。
来源: 教育在线专升本50高频短语 + 21shipin by/call/carry/come/cut 短语。
"""
import json

NEW = [
    # —— 教育在线 50 高频短语 ——
    ("in the way", "挡路，阻碍，妨碍", "介词短语"),
    ("make a guess at", "对…进行猜测", "动词短语"),
    ("blind sb. to sth.", "使某人看不到某物，使某人对某物丧失判断力", "动词短语"),
    ("contribute to sth.", "促成，导致；有助于，增添；捐助，贡献；撰稿，投稿", "动词短语"),
    ("seek to do sth.", "设法做某事", "动词短语"),
    ("in part", "部分地；在某种程度上", "介词短语"),
    ("vary from…to…", "从…变为…；在…与…之间变化", "动词短语"),
    ("and the like", "等等，诸如此类", "关联短语"),
    ("point of view", "观点，看法", "固定句式"),
    ("apply for", "申请，请求", "动词短语"),
    ("day-to-day", "日常的，每日常规工作的；逐日的", "关联短语"),
    ("have no idea", "不知道；无能为力", "固定句式"),
    ("take the trouble to do sth.", "费力做某事，不辞劳苦做某事", "动词短语"),
    ("have trouble in doing sth.", "做某事有困难", "固定句式"),
    ("put oneself in sb.'s place", "设身处地替某人着想", "固定句式"),
    ("to one's disadvantage", "处于不利地位", "介词短语"),
    ("ask for", "要求，请求，要价", "动词短语"),
    ("together with", "和，连同", "关联短语"),
    ("in every respect", "在各个方面", "介词短语"),
    ("in other words", "换句话说，也就是说", "固定句式"),
    ("consist of", "由…组成，由…构成", "动词短语"),
    ("a large number of", "大量的", "数量短语"),
    ("a little", "一点，少量", "数量短语"),
    ("a matter of", "大约，左右；…的问题", "数量短语"),
    ("a sort of", "一种", "数量短语"),
    ("a taste for sth.", "对…的爱好", "数量短语"),
    ("above all", "首先，尤其是", "关联短语"),
    ("add up to", "合计达", "动词短语"),
    ("add up", "加起来，总计", "动词短语"),
    ("arise from", "由…引起", "动词短语"),
    ("arrange for sb. to do sth.", "安排…做…", "动词短语"),
    ("arrive at", "到达(小地方)；得出，作出", "动词短语"),
    ("arrive in", "到达(大地方)", "动词短语"),
    ("be ashamed of", "以…为羞耻", "be+形+介词"),
    ("assure sb. of sth.", "向…保证，使…确信", "动词短语"),
    ("attach to", "缚，系，结；附属于", "动词短语"),
    ("make an attempt at doing sth.", "试图做…", "动词短语"),
    ("attend to", "注意，照顾", "动词短语"),
    ("attitude to/toward", "对…的态度，看法", "固定句式"),
    ("attribute…to…", "把…归因于…，认为…是…的结果", "动词短语"),
    ("on the average", "平均", "介词短语"),
    ("be aware of", "意识到，知道", "be+形+介词"),
    ("at the back of", "在…后面", "介词短语"),
    ("in the back of", "在…后部(里面)", "介词短语"),
    ("be on one's back", "卧病不起", "be+形+介词"),
    ("at one's back", "支持，维护", "介词短语"),
    ("turn one's back on sb.", "不理睬(某人)，背弃，抛弃", "固定句式"),
    ("behind one's back", "背着某人(说坏话)", "介词短语"),
    ("be based on", "基于", "be+形+介词"),
    ("on the basis of", "根据…，在…基础上", "介词短语"),
    ("beat…at", "在…运动项目上打赢", "动词短语"),
    ("in case of", "如果发生…，万一", "介词短语"),
    ("in the case of", "至于…，就…而言", "介词短语"),
    # —— 21shipin by 短语 ——
    ("by accident", "偶然地", "介词短语"),
    ("by chance", "碰巧；偶然地", "介词短语"),
    ("day by day", "一天天地", "关联短语"),
    ("by and by", "不久", "关联短语"),
    ("learn by heart", "记熟；背诵", "动词短语"),
    ("by mistake", "错误地；由于疏忽所致", "介词短语"),
    ("by oneself", "独自地", "介词短语"),
    ("one by one", "一个一个地", "关联短语"),
    ("by the way", "顺便说(问)", "关联短语"),
    ("by turns", "轮流", "介词短语"),
    ("side by side", "肩并肩；并排；一起", "关联短语"),
    ("by the side of", "在…附近", "介词短语"),
    # —— call 短语 ——
    ("call at", "访问(某地)，拜访(某地)", "动词短语"),
    ("call back", "回电话", "动词短语"),
    ("call for", "提倡，号召；要求，需要；去接某人/物", "动词短语"),
    ("call for help", "呼救", "动词短语"),
    ("call in", "请来；召集；来访；打电话", "动词短语"),
    ("call off", "取消", "动词短语"),
    ("call on/upon", "号召；要求；拜访(某人)", "动词短语"),
    ("call out", "大声呼喊；叫喊", "动词短语"),
    ("call sb. names", "谩骂某人", "固定句式"),
    ("call up", "给…打电话；使人想起", "动词短语"),
    # —— carry 短语 ——
    ("be carried away", "变得很激动；失去自制力", "be+形+介词"),
    ("carry on", "继续进行；开展", "动词短语"),
    ("carry out", "实施；执行", "动词短语"),
    ("carry through", "帮…渡过难关；成功完成", "动词短语"),
    # —— come 短语 ——
    ("come about", "(尤指未经计划地)发生；造成", "动词短语"),
    ("come across", "被理解；偶然遇到", "动词短语"),
    ("come along", "一道去；进展；出现", "动词短语"),
    ("come around/round", "拜访；探访；苏醒", "动词短语"),
    ("come back", "回来；再度流行", "动词短语"),
    ("come back to life", "复活", "动词短语"),
    ("come by", "(顺路)造访；获得(稀有或很难得到的事物)", "动词短语"),
    ("come down", "下降；下落", "动词短语"),
    ("come from", "出生于；来自", "动词短语"),
    ("come into being", "出现；产生；形成", "动词短语"),
    ("come into effect", "开始生效", "动词短语"),
    ("come into sight/view", "进入视野；被看见", "动词短语"),
    ("come into use", "开始使用(无被动)", "动词短语"),
    ("come into power", "执政；就职", "动词短语"),
    ("come on", "快点；进展；算了吧", "动词短语"),
    ("come out", "出现；出版；发表；开花；显示", "动词短语"),
    ("come over", "来访；拜访", "动词短语"),
    ("come to", "涉及；谈及；共计；达成；苏醒", "动词短语"),
    ("come to a conclusion", "得出结论", "动词短语"),
    ("come to an end", "结束", "动词短语"),
    ("come to life", "变得活跃", "动词短语"),
    ("come to light", "泄露(真相)；被发现", "动词短语"),
    ("come to one's mind", "想起", "动词短语"),
    ("come up", "长出，发芽；升起；被提出", "动词短语"),
    ("come up with", "(突然)想出(主意、计划等)", "动词短语"),
    ("when it comes to…", "当说到…", "固定句式"),
    # —— cut 短语 ——
    ("cut away", "切除；剪去；砍掉", "动词短语"),
    ("cut back", "缩减；削减", "动词短语"),
    ("cut down", "减少，削减；缩小", "动词短语"),
    ("cut in", "插嘴；超车", "动词短语"),
    ("cut off", "切掉；阻碍", "动词短语"),
    ("cut out", "剪下；删除", "动词短语"),
    ("cut up", "切碎", "动词短语"),
]

p = "app/data/zsb_phrases.json"
doc = json.load(open(p, encoding="utf-8"))
if isinstance(doc, list):
    items = doc
else:
    items = doc.get("items") or doc.get("phrases") or []

existing = {(it.get("phrase", "") or "").lower(): it for it in items}
added = 0
for phrase, meaning, cat in NEW:
    k = phrase.lower()
    if k in existing:
        continue
    items.append({"phrase": phrase, "meaning": meaning, "cat": cat})
    existing[k] = {"phrase": phrase}
    added += 1

# 写回
if isinstance(doc, dict):
    for k in doc:
        if isinstance(doc[k], list):
            doc[k] = items
            break
    json.dump(doc, open(p, "w", encoding="utf-8"), ensure_ascii=False)
else:
    json.dump(items, open(p, "w", encoding="utf-8"), ensure_ascii=False)

print(f"搜集条目 {len(NEW)}, 新增 {added}, 去重后总数 {len(items)}")
