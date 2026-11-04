# -*- coding: utf-8 -*-
import io
P = r"D:\远程传输\VocaFlash\TUTORIAL_COACH_PLAN.md"
s = io.open(P, encoding="utf-8").read()
marker = "## 建设路线"
progress = '''## 实施进度（2026-08-18）
- ✅ 阶段一 · 体验层（f8eb54a）：单卡全屏流 + 进度条 + 跟做全改选择题（160/160，答案必在选项、洗牌）+ 三档回译 + 连续答对通关 + 进度记忆/恢复
- ✅ 阶段二 · 内容层（62d6b9e 前半）：每道跟做的每个错误选项预挂「误概念标签 + 错因文案」（规则生成，代词格/连词/介词/限定词/动词形式/单复数/比较级/词性/词序等 12 类）
- ✅ 阶段三 · 智能层（62d6b9e）：误概念追踪（localStorage）→ 数据面板 Top3；AI 错因诊断（DeepSeek 讲解「为什么对/为什么错/记忆」，无 Key 退回规则错因）；复习闭环（错题进队列 → 重开优先复习 → 答对出队）；目录待复习徽标；收网数据面板（掌握度/常错点/距 146）
- ⏳ 待办：FSRS 风格记忆曲线调度（当前复习队列为「答对出队」，未按间隔排期）；28 篇中英镜像逐篇润色

## 建设路线
'''
assert marker in s
s = s.replace(marker, progress, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("plan updated")
