# -*- coding: utf-8 -*-
"""批量抓取新东方专升本英语真题详情页（curl，防反爬 sleep）。
输入: scripts/tmp/kool_english_links.json（collect_kool_links.py 产物）
筛选: 真题试卷类（含"真题"且含"答案"，排除查询/汇总/作文/短语类）
输出: scripts/tmp/exams2/<source>.html
"""
import json
import re
import subprocess
import time
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0"
TMP = Path(__file__).resolve().parent / "tmp"
LINKS = TMP / "kool_english_links.json"
OUT = TMP / "exams2"
OUT.mkdir(parents=True, exist_ok=True)

EXCLUDE = ["哪里", "查询", "汇总", "高频", "作文", "题型及分值", "有听力吗",
           "多少分", "院校", "20+", "范文", "特点及分析", "主题整理", "历年真题试卷",
           "哪里能", "如何搞定", "备考", "模拟"]


def is_paper(title: str) -> bool:
    if "真题" not in title and "试题" not in title:
        return False
    if any(k in title for k in EXCLUDE):
        return False
    return True


def main():
    links = json.loads(LINKS.read_text(encoding="utf-8"))
    papers = {u: t for u, t in links.items() if is_paper(t)}
    print(f"筛选试卷类: {len(papers)} / {len(links)} 篇")
    fetched = 0
    for url, title in papers.items():
        # 文件名: 从 title 提取 年份+省份
        m_year = re.search(r"(20\d{2})", title)
        m_prov = re.search(r"(山东|吉林|北京|河北|江西|山西|湖北|湖南|河南|贵州|四川|陕西|天津|安徽|重庆|广东|江苏)", title)
        name = f"{(m_year.group(1) if m_year else 'xxxx')}_{(m_prov.group(1) if m_prov else 'xx')}_{url[-6:-5]}"
        path = OUT / f"{name}.html"
        if path.exists() and path.stat().st_size > 20000:
            print(f"  已存在 {name}")
            continue
        r = subprocess.run(["curl", "-sL", "--max-time", "40", "-A", UA, "-o", str(path), url],
                           capture_output=True, timeout=60)
        sz = path.stat().st_size if path.exists() else 0
        ok = "OK" if sz > 20000 else "FAIL"
        print(f"  [{ok}] {name} ({sz} bytes) {title[:40]}")
        if ok == "OK":
            fetched += 1
        time.sleep(1.2)
    print(f"DONE, 新抓 {fetched} 篇")


if __name__ == "__main__":
    main()
