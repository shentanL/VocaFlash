# -*- coding: utf-8 -*-
"""提取 52jingsai 语法教程文章 → app/data/grammar_tutorials.json。

源文件（GBK html, scripts/tmp/）:
  52js_16725.html 英语倒装句精讲
  52js_17623.html 时态&语态专题（含真题回顾）
  52js_16702.html 大英赛词汇语法题型分析
  52js_17585.html 专升本语法考纲与考点范围（大纲）

输出: {tutorials: [{id, title, category, content, source}]}
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
TMP = BASE / "tmp"
OUT = BASE.parent / "app" / "data"

FILES = [
    ("52js_16725.html", "倒装句", "句子结构"),
    ("52js_17623.html", "时态与语态", "动词"),
    ("52js_16702.html", "词汇语法题型分析", "备考指南"),
    ("52js_17585.html", "专升本语法考纲与考点", "考纲"),
]

# 推广/导航/页脚行过滤
# 页脚起始标记（正文收集在此截断，一劳永逸不逐词过滤）
FOOTER_MARK = re.compile(
    r"^(标题$|暂时没有组队|需求人才|全站热门|热门英语|热门信息|交流社区|论坛|联系方式|团队介绍|"
    r"Archiver|Powered by|GMT\+8|返回顶部|本页永久地址|上一篇|下一篇|相关阅读|推荐阅读)"
)

SKIP = re.compile(
    r"^(摘要|微信|公众号|回复|专四|扫描|二维码|来源|关键字|上一篇|下一篇|评论|分享到|"
    r"联系方式|团队介绍|Archiver|Powered by|GMT\+8|返回顶部|更多内容|栏目导航|热门搜索|"
    r"设为首页|收藏本站|快捷导航|推荐|相关阅读|本文|阅读全文|查看全文|收起全文|"
    r"登录|注册|搜索|热搜|新闻资讯|比赛信息|公益征集|青年机遇|校园大使|赛事汇总|"
    r"荣誉嘉奖|创业大赛|英语竞赛|榜单竞赛|营销策划|金融比赛|大学生比赛|文章|帖子|用户|"
    r"门户|查看内容|评论:|日期|202[0-9]|&rsaquo;|我爱竞赛网|比赛交流群|商业|设计|科技IT|"
    r"微信扫描|关注|即可获取|即可获得|真题资料|QQ群|群号|活动|推荐阅读|最新推荐|"
    r"摘要|如果说|查看这篇|可领取|“|乡村振兴|比赛经验交流|发布比赛|版权与免责声明|"
    r"第六届全国|初赛作品|截止时间|比赛经验|更多|推广合作|策划冠名|开启辅助访问|"
    r"快捷导航|没有帐号|立即注册|自动登录|找回密码|只需一步|快速开始|首页|广告创意|"
    r"阿那亚|虾米音乐节|招募|餐水|住宿|可观|证书|演\+|账号|Email|密码|[:：]|"
    r"王琳凯|华晨宇|莫文蔚|ONER|沙一汀|黄誉博|礼包|演出|音乐节|多岗位|【可观|包餐水|"
    r"·|\( *更多 *\)|全站热门|英语词汇|^\d{2,6}$|第六届|大学生英语词汇|大赛|"
    r"NCEVC|应急科普|华夏行|信息安全专题|【词汇|【翻译|【写作|【NCEVC|外文奖|创研杯|第四届|第五届|交流社区)"
)
SKIP_START = re.compile(r"^(1?[0-9]?\d、?\s*当以|设有|本页|热帖|版主|uid|帖子主题)")


def clean_lines(lines: list[str]) -> list[str]:
    out = []
    for l in lines:
        s = l.strip()
        if not s or len(s) < 2:
            continue
        # 页脚装饰行（'热门英语竞赛 · · ·' 等）一次性覆盖
        if "· ·" in s:
            continue
        if SKIP.match(s) or s in ("|", "&rsaquo;", "-->"):
            continue
        out.append(s)
    return out


def extract(path: Path) -> dict | None:
    raw = path.read_bytes().decode("gbk", errors="replace")
    title_m = re.search(r"<title>([^<]*)</title>", raw)
    full_title = re.sub(r"\s*[-_|]\s*(新闻资讯|我爱竞赛网).*$", "", (title_m.group(1) if title_m else path.stem)).strip()
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw)
    text = re.sub(r"<[^>]+>", "\n", text)
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
                .replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'"))
    lines = [l.strip() for l in text.split("\n")]
    # 正文起点：文章标题行（排除 head 区 <title> 文本——其带 " - 新闻资讯" 后缀）
    title_key = re.sub(r"^【[^】]*】\s*", "", full_title).strip()[:12]
    start = None
    for i, l in enumerate(lines):
        if title_key and title_key in l and " - " not in l and "新闻资讯" not in l:
            start = i + 1
            break
    if start is None:
        # 回退：找摘要行后的内容
        for i, l in enumerate(lines):
            if l == "摘要":
                start = i + 2
                break
    if start is None:
        return None
    # 跳过摘要 + 公众号推广区（空行/摘要/微信扫描/公众号/回复/领取/获取/“引号行）
    while start < len(lines):
        s = lines[start].strip()
        if (not s or s == "摘要" or s.startswith((":", "：")) or "微信扫描" in s or "公众号" in s
                or s in ("回复", "专四") or "即可获取" in s or "即可获得" in s
                or "领取" in s or s.startswith("“") or s.startswith("扫描")
                or re.match(r"^[\d\-:：|]+$", s)):
            start += 1
        else:
            break
    # 正文结束：页脚标记（"· ·"装饰行/全站热门/交流社区/Archiver 等）
    end = len(lines)
    for i in range(start, len(lines)):
        s = lines[i].strip()
        if "· ·" in s or FOOTER_MARK.match(s):
            end = i
            break
    body = clean_lines(lines[start:end])
    # 尾部裁剪：丢弃连续纯中文行（文章信息区/组队区等，语法正文含英文例句特征）
    while body and not re.search(r"[A-Za-z]", body[-1]):
        body.pop()
    if len(body) < 10:
        return None
    return {"title": full_title, "content": "\n".join(body), "body_lines": len(body)}


def main():
    tutorials = []
    for fn, title, category in FILES:
        path = TMP / fn
        if not path.exists():
            print(f"{fn}: 缺失")
            continue
        item = extract(path)
        if item is None:
            print(f"{fn}: 提取失败")
            continue
        tutorials.append({
            "id": len(tutorials) + 1,
            "title": item["title"],
            "category": category,
            "content": item["content"],
            "source": fn.replace(".html", ""),
        })
        print(f"{fn}: {item['title'][:40]} | {item['body_lines']} 行正文")
    target = OUT / "grammar_tutorials.json"
    target.write_text(json.dumps({"tutorials": tutorials}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print(f"-> {target.name}: {len(tutorials)} 篇教程")
    if tutorials:
        t = tutorials[0]
        print("样例:", t["title"], "|", t["content"][:80].replace("\n", " "), "...")


if __name__ == "__main__":
    main()
