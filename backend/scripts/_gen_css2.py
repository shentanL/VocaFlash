# -*- coding: utf-8 -*-
import io

extra = r'''
/* 阶段二/三：误概念标签 + 数据面板 + 复习徽标 */
.coach-mis { color: var(--danger); font-weight: 800; display: flex; gap: 6px; align-items: center; }
.coach-dash { margin-top: 16px; text-align: left; padding: 14px 16px; border: 2px solid var(--border);
  border-radius: 14px; background: var(--panel-2); }
.cd-row { display: flex; justify-content: space-between; align-items: center; font-size: 13.5px; font-weight: 800; margin-bottom: 6px; }
.cd-row b { color: var(--accent-hi); font-size: 16px; }
.coach-dash .pbar { height: 10px; }
.cd-sec { margin-top: 14px; }
.cd-lab { font-size: 12px; font-weight: 800; color: var(--dim); display: flex; gap: 6px; align-items: center; margin-bottom: 8px; }
.cd-tag { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px;
  border-radius: 10px; background: var(--panel-3); margin-bottom: 6px; font-size: 13px; font-weight: 700; }
.cd-tag b { color: var(--danger); }
.cd-none { font-size: 12.5px; color: var(--faint); }
'''
io.open(r"scripts\_coach_style_extra.css", "w", encoding="utf-8", newline="\n").write(extra)
# 合并到主 css 文件
main = io.open(r"scripts\_coach_style.css", encoding="utf-8").read()
io.open(r"scripts\_coach_style.css", "w", encoding="utf-8", newline="\n").write(main.rstrip() + "\n" + extra)
print("css extra appended, total", len(main) + len(extra))
