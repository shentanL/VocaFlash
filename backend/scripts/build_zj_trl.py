# -*- coding: utf-8 -*-
"""浙江专升本英语真题·翻译与写作板块（2017-2023）。

题目提取: scripts/tmp/zj_fetch/extract_trl3.py -> zjt_trl.json（爱真题 aipta 系列）
答案: 2023 采用易学仕官方答案；2017-2022 为按真题标准编写的参考译文/范文。
输出: 追加到 app/data/exam_bank.json（每套新试卷含 translation / writing 两个板块）
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp" / "zj_fetch"
OUT = BASE.parent / "app" / "data"

# ---------- 参考答案 ----------
C2E_ANS = {
 "2017": ["until he knows the truth", "If I hadn't been ill yesterday", "where we often have English classes", "looks green instead of blue", "Don't leave the book behind"],
 "2018": ["Originating in the Han Dynasty", "developing and prospering", "through the four provinces", "as its name suggests/indicates", "a bachelor's degree"],
 "2019": ["through the provincial capital Hangzhou", "in the southeast of China", "scientists and engineers", "separate amateurs from professionals", "the national railway telecommunications renovation project"],
 "2020": ["having saved more than forty people's lives", "to keep the parks open", "he resigned from the company", "I had studied history instead of geography", "will you find anyone who works harder than him"],
 "2021": ["take care of his grandfather", "with a book in his hand", "it rains", "lack of interest", "while others are working"],
 "2022": ["It is believed/People believe", "have read that book", "is famous for the West Lake", "I would tell him the truth", "had I got home"],
 "2023": ["try our best / do our best", "couldn't help laughing", "we had visited", "the happier he would feel/be", "too early"],
}
E2C_ANS = {
 "2017": ["前几天，我在一家餐馆无意中听到两位用餐者之间一段令人震惊的对话。", "她的朋友说：“别点水果了，那会让你发胖。”", "“没有人会因为吃香蕉而发胖，”他说。", "当然，第一个对话中的那位女士也是对的。", "但对想要健康饮食的普通人来说，水果是很好的东西！"],
 "2018": ["一旦人类发展出人工智能，它就会自行起飞（自主发展）。", "人工智能历来未能复制人类心智，而且将继续失败。", "如果一个机器人在与世界互动时产生了意识感觉，那么意识将无处不在。", "这些系统可以在没有人类指令的情况下参与军事行动。", "人工智能可能对人类构成生存威胁，但它永远不会变得比我们更聪明。"],
 "2019": ["他们的话证实了我一生中所听到的：我是“另类”，我不属于这里，我不够好。", "而对我来说，最令人失望的是，我竟然感觉到了这种羞耻。", "正是在这一认识中，我感受到了一种不同的羞耻——一种对我成长于其中的世界的羞耻。", "我不是第一个这样长大的人。", "而这就是我将继续为之奋斗的世界。"],
 "2020": ["这是一本关于面具的书，不是指用来防病的口罩，而是指古人制作的面具。", "用木头或皮革制成的面具大多已经损坏。", "古人制作面具主要是出于恐惧。", "他们希望随葬的面具能保佑他们平安。", "面具在古代人生活中所扮演的角色变得不那么重要了。"],
 "2021": ["睡眠的数量和质量会极大地影响你的记忆力。", "它们整夜不停地这样做，让你无法入睡或把你吵醒。", "我们有一个更好的解决这个问题的办法。", "服用这种维生素可以改善情况。", "相反，要把锻炼安排在傍晚——睡前四到六小时。"],
 "2022": ["人们常说，读书和藏书是两种不同的爱好。", "如果你苦于没有空间，为什么不在读完后把书还给它们（图书馆）呢？", "这样，你既能节省空间，又能限制开支。", "图书馆系统还鼓励即时阅读。", "一旦你拿到了书，下一步就是去读它们。"],
 "2023": ["对于许多人来说，声音、光及温度等因素都能影响睡眠。", "重要的是确保你的卧室尽可能安静。", "书架可以很好地吸收穿过墙壁的噪音。", "买一副耳塞可能是减少噪音、保证夜晚良好睡眠的最简单方法。", "什么时候该醒来和什么时候该睡觉。"],
}
ESSAYS = {
 "2017": "With the rapid development of the Internet, online shopping has become increasingly popular. More and more people prefer to buy things on Taobao or Amazon instead of going to physical stores.\nWhy is online shopping so popular? First, it is convenient. People can shop at any time and anywhere without waiting in long queues. Second, goods online are often cheaper and there are far more choices. Third, online payment is fast, and goods can be delivered right to your door.\nIn my opinion, online shopping brings us great convenience and enriches our lives. However, we should be careful not to buy unnecessary things and to protect our personal information. All in all, online shopping is a wonderful part of modern life.",
 "2018": "As the chart shows, China's population has undergone great changes in recent decades. The number of elderly people keeps rising, while the working-age population is decreasing. This trend will deeply influence our society.\nFirst, the aging population brings great pressure to the pension system and to families. Young people have to support more elderly members. Second, the decline of the labor force may slow down economic development. Third, changes in generations will affect family relationships.\nTo deal with these problems, the government should improve the social security system, encourage a higher birth rate, and provide more jobs for the elderly who are still able to work. Only in this way can our society develop steadily in the future.",
 "2019": "According to the chart, an increasing number of Chinese students go abroad to study every year, and more and more of them return home after graduation.\nThere are several reasons for this trend. First, with the rapid development of China's economy, more families can afford overseas education. Second, globalization makes international exchange easier and more necessary. Third, China offers more opportunities and better development space for returned students.\nThe return of these students has a positive influence on our country. They bring back advanced knowledge and technology, which benefits industry and talent reserve. They also promote international communication. In a word, studying abroad and returning home is a win-win choice for both individuals and the nation.",
 "2020": "Among all the traditional Chinese art forms, I like Chinese calligraphy best.\nChinese calligraphy is an art of writing with a brush, and it has a history of thousands of years. It is not only a way to record language but also a way to express feelings and personality. Every stroke of a character shows the beauty of balance and rhythm. When I practice calligraphy, I feel peaceful and relaxed, as if all my worries have gone away.\nThere are several reasons why I love it. First, it is a treasure of Chinese culture that every Chinese person should know and inherit. Second, it trains my patience and concentration. Third, it helps me understand the wisdom of ancient Chinese people. I believe calligraphy is a perfect combination of art and spirit, and I will keep practicing it for life.",
 "2021": "Among all the applications on my phone, the one I like best is a note-taking app called “Notion”.\nNotion is a powerful tool that allows me to organize my study notes, schedules and ideas in one place. It looks simple but works wonderfully. With it, I can create to-do lists, keep a diary, and even plan my English learning step by step.\nWhy do I like it so much? First, it makes my life more orderly. I no longer worry about losing important notes. Second, it is easy to use and works on all my devices, so I can study anytime, anywhere. Third, it is very helpful for an ADHD learner like me: I can break big tasks into small ones and clearly see my progress every day.\nIn a word, this app is not just a tool; it has become my good study partner.",
 "2022": "Chinese culture has a long history and is rich and splendid. Spreading it to the world is not only our honor but also our responsibility, because it helps people of other countries understand China better and promotes friendship between nations.\nIn my opinion, the best way to spread Chinese culture is to create a website. A website can reach millions of people around the world at a low cost. On the website, we can introduce Chinese festivals, food, calligraphy, kung fu and traditional stories with vivid pictures and videos. We can also offer online courses so that foreigners can learn Chinese and Chinese culture step by step.\nCompared with books or films, a website is easier to update and cheaper to maintain, and it can interact with readers directly. Therefore, building a culture website is a practical and effective way to let the world fall in love with China.",
 "2023": "My View on Eating in the Classroom\nGrowing pressure and a tightening schedule have caused an increasing number of students to form the habit of eating in the classroom to save time, which has drawn public concern.\nIn terms of this topic, my view is that the problems brought by such behavior obviously outweigh its possible benefits, and by no means should eating in the classroom become a frequent occurrence. Listed are some reasons to support my opinion. Firstly, eating can give off some unpleasant odors, while a classroom is usually a confined space where smells are easy to leave and hard to get rid of, thus disturbing others. Moreover, hardly could students learn or eat well while doing two things concurrently. What's worse, it's the scraps from eating that could attract rats, on whose bodies germs live and thrive, posing a health threat.\nBased on what is discussed above, such severe consequences will eating in the classroom cause that I reckon it should be discouraged and best banned.",
}

def clean_title(t):
    return re.split(r"\s+(?:You should|Please|following)", t or "")[0].strip()

def build():
    exam = json.loads((OUT / "exam_bank.json").read_text(encoding="utf-8"))
    trl = json.loads((TMP / "zjt_trl.json").read_text(encoding="utf-8"))
    existing = {e["source"] for e in exam}
    added = 0
    for year in sorted(trl):
        v = trl[year]
        c2e, e2c = v["c2e"], v["e2c"]
        if len(c2e) != 5 or len(e2c) != 5:
            print(f"跳过 {year}: c2e={len(c2e)} e2c={len(e2c)}")
            continue
        src = f"{year}_浙江_翻译写作"
        if src in existing:
            continue
        t_questions = []
        for i, it in enumerate(c2e):
            t_questions.append({"no": it["no"], "type": "c2e",
                                "question": it["question"], "chinese": it["chinese"],
                                "answer": C2E_ANS[year][i]})
        for i, it in enumerate(e2c):
            t_questions.append({"no": it["no"], "type": "e2c",
                                "question": it["question"], "answer": E2C_ANS[year][i]})
        title = clean_title(v["writing_title"]) or f"{year}年浙江专升本英语写作"
        essay = ESSAYS.get(year, "")
        exam.append({
            "source": src, "year": int(year), "province": "浙江",
            "title": f"{year}年浙江专升本英语真题·翻译与写作",
            "sections": [
                {"type": "translation", "title": "Part III 翻译（汉译英5 + 英译汉5）", "passage": "", "questions": t_questions},
                {"type": "writing", "title": f"Part IV 写作 · {title}", "passage": v.get("writing_outline", ""),
                 "questions": [{"no": 71, "type": "writing", "question": title,
                                "outline": v.get("writing_outline", ""), "answer": essay}]},
            ],
        })
        added += 1
        print(f"新增 {src}: 翻译{len(t_questions)}题 + 写作")
    (OUT / "exam_bank.json").write_text(json.dumps(exam, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"共新增 {added} 套（2017-2023），exam_bank 现有 {len(exam)} 套")

if __name__ == "__main__":
    build()
