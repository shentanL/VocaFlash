# 主任务按钮"一键直达"改造方案（杜绝摆设）

## 问题
首页主任务卡「开始今日任务」href 只到功能页首页（如 /tutorials、/practice?tab=exam、/study?deck=x），
用户还得自己找具体任务 = 摆设。

## 方案：每个页面支持 URL 深度直达参数，主任务按钮带参数

### 1. study.js（背单词）
- 支持 ?mode=normal&auto=1 → 页面加载后自动 startSession("normal")
- 支持 ?mode=micro&auto=1 → 自动 startSession("micro")

### 2. tutorials.js（语法教程）
- 支持 ?open=<tutorial_id> → 自动打开指定教程（已有 open 逻辑？需确认）
- 至少支持 ?tab=ref 已有；新增 ?open=id 直达单篇

### 3. practice.js（真题）
- 已有 ?tab=exam；新增 ?source=<source>&section=<idx> → 自动 startExam 对应小节

### 4. vocab.js（词库）
- 已有 ?tab=；确认词组/熟词僻义 tab 值，主任务带 tab 直达

### 5. pronounce.js（发音）
- 已有 ?word=；主任务 href=/pronounce 即可（页面本身是任务页）

## 首页主任务 href 映射（来自 STAGES）
- L1 音标: /pronounce（直达）
- L2 核心词: /study?deck=zhuanshengben&mode=normal&auto=1
- L3 语法: /tutorials（默认第1篇语法教程可看；或 /tutorials?open=grammar-1）
- L4 词组: /vocab?tab=phrases
- L5 阅读: /practice?tab=exam&source=<最新浙江卷>&section=<阅读小节idx>（或保留tab=exam）
- L6 完形: /practice?tab=exam&section=<完形小节>
- L7 翻译写作: /practice?tab=exam&section=<翻译小节>
- L8 真题: /practice?tab=exam

## 落地顺序
1. study.js auto 参数
2. practice.js source/section 参数
3. vocab.js tab=phrases 确认
4. tutorials.js open 参数（若需要）
5. index.js 主任务 href 带参数
