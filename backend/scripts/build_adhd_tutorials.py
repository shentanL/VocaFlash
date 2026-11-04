# -*- coding: utf-8 -*-
"""合并 ADHD 语法教程内容 → app/data/grammar_tutorials.json。

内容覆盖浙江省专升本英语考纲《语法知识精讲》全部章节：
  第一章 零基础入门 / 第二章 基础词法 / 第三章 核心动词 / 第四章 三大从句 / 第五章 特殊句式
每条教程字段:
  id, title, category, level(入门/进阶), est_minutes, tags, content, source
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

from adhd_content_part1 import PART1
from adhd_content_part2 import PART2
from adhd_content_part3 import PART3
from adhd_content_part4 import PART4
from adhd_content_part5 import PART5
from adhd_content_part6 import PART6

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "app" / "data"
TARGET = OUT / "grammar_tutorials.json"

ALL = PART1 + PART2 + PART3 + PART4 + PART5 + PART6


def main():
    tutorials = []
    for i, t in enumerate(ALL, start=1):
        item = {"id": i}
        item.update(t)
        tutorials.append(item)

    payload = json.dumps({"tutorials": tutorials}, ensure_ascii=False, indent=1)
    # 内容未变则不重复备份/写入
    if TARGET.exists() and TARGET.read_text(encoding="utf-8") == payload:
        print(f"-> {TARGET.name} 内容未变化，跳过")
        return
    backup_dir = OUT / "backup_vocab"
    backup_dir.mkdir(exist_ok=True)
    if TARGET.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = backup_dir / f"grammar_tutorials_{stamp}.json"
        shutil.copy2(TARGET, bak)
        print(f"备份旧教程 -> {bak.name}")
    TARGET.write_text(payload, encoding="utf-8")
    total_chars = sum(len(t["content"]) for t in tutorials)
    print(f"-> {TARGET.name}: {len(tutorials)} 篇教程 | 总字数 {total_chars}")
    for t in tutorials:
        print(f"  {t['id']:>2}. [{t['category']}] {t['title']} | {t['est_minutes']}min | {len(t['content'])}字")


if __name__ == "__main__":
    main()
