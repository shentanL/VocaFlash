# 真题演练工作流：题库怎么来、怎么加、怎么验

> 目标：让「真题演练」的每一张浙江卷都**题型全覆盖（71 题）**、答案可溯源、数据可校验，
> 做题体验一题一屏不闪跳、完形整篇显示、七选五/选词填空用选项池作答。

## 1. 现状（2026-08-16 基准）

- 主库：`backend/app/data/exam_bank.json`，共 **44 套卷**
- 浙江完整卷 **9 套（2017-2025），每套 71 题**，题型全覆盖：
  - 阅读 4 篇 × 5 题（1-20）
  - 七选五 5 题（21-25）
  - 选词填空 10 空（26-35）
  - 完形填空 20 空（36-55）
  - 篇章问答 5 题（56-60）
  - 翻译 10 题（61-70：汉译英 5 + 英译汉 5）
  - 写作 1 题（71）
- 其余：山东/吉林历年卷（部分题型）+ 浙江老卷分题型（新迈阅读卷、翻译写作卷、篇章问答专项）

### 数据来源
| 年份 | 来源 | 说明 |
|------|------|------|
| 2017/2018 | aipta.com 真题页（HTML 解析） | 题目+选项来自 aipta；答案由官方文档/原文推导，见 `backend/scripts/fill_2017_2018_answers.py` |
| 2019-2023 | 现有库（新迈/官网）+ aipta 篇章问答 | 阅读/完形答案来自新迈；SAQ 从 aipta 提取 |
| 2024/2025 | 官方真题 PDF（dddjyzsb.cn） | 完整官方卷：2024 蓝鲸/糖/鸟鸣/音乐；2025 DeepSeek/火车旅行/雪橇犬/年长动物 |
| 2025 答案 | renrendoc 532647039 解析 | 官方答案解析 |

## 2. 数据结构（exam_bank.json）

```json
{
  "source": "2025_浙江_官方完整卷",
  "year": 2025,
  "province": "浙江",
  "title": "2025年浙江省专升本《英语》真题（官方完整卷 · 题型全覆盖）",
  "sections": [
    {
      "type": "reading",              // reading / cloze / saq / translation / writing
      "title": "Part I Section A Format I Passage One",
      "passage": "……文章全文……",
      "questions": [
        { "no": 1, "question": "……", "options": {"A":"…","B":"…","C":"…","D":"…"}, "answer": "B" }
      ]
    },
    {
      "type": "cloze",
      "title": "Part I Section A Format II 七选五（句意还原）",
      "passage": "……含 21. ______ 空位……",
      "options": [ {"key":"A","text":"…"}, … 共 7 个 ],
      "questions": [ { "no": 21, "answer": "A" }, … ]
    },
    {
      "type": "cloze",
      "title": "Part I Section B 选词填空（Banked Cloze）",
      "passage": "……含 26 空位……",
      "options": [ {"key":"A","text":"…"}, … 共 15 个 ],
      "questions": [ { "no": 26, "answer": "H" }, … ]
    },
    {
      "type": "saq",
      "title": "Part II Section B 篇章问答（Short Answer Questions）",
      "passage": "……",
      "questions": [ { "no": 56, "type": "saq", "question": "…", "answer": "…" }, … ]
    },
    {
      "type": "translation",
      "title": "Part III 翻译（汉译英5 + 英译汉5）",
      "passage": "……英译汉短文……",
      "questions": [
        { "no": 61, "type": "c2e", "question": "…", "chinese": "中文提示", "answer": "…" },
        { "no": 66, "type": "e2c", "question": "…", "answer": "中文译文" }
      ]
    },
    {
      "type": "writing",
      "title": "Part IV 写作 · …",
      "passage": "",
      "questions": [ { "no": 71, "type": "writing", "question": "题目", "outline": "提纲", "answer": "范文" } ]
    }
  ]
}
```

## 3. 如何新增一张卷（标准流程）

1. **拿题目**：优先官方 PDF（如 dddjyzsb.cn 真题 PDF，带 UA 抓取）或 aipta 真题页。
   - PDF 用 `pdfplumber`/`pymupdf` 按栏提取（见 `research/_dump_src.py` 思路）；
   - aipta 用 `research/aipta_*.txt` + `backend/scripts/build_full_zj_papers.py` 解析。
2. **拿答案**：官方答案解析 / renrendoc 解析页 / jinchutou 真题文档。
3. **入库**：把卷对象追加到 `exam_full_zj.json`（浙江完整卷）→ 运行 `research/_merge_force.py` 合并进主库。
4. **校验**：运行 `backend/scripts/validate_exam_bank.py`，必须「全部浙江完整卷校验通过」。
5. **测试**：`cd backend && .venv\Scripts\python.exe -m pytest tests -q`，基准 212 passed。

## 4. 常用脚本

| 脚本 | 作用 |
|------|------|
| `backend/scripts/build_full_zj_papers.py` | 从 aipta 文本+现有库重建 2017-2023 完整卷 |
| `backend/scripts/build_2024_zj.py` / `build_2025_zj.py` | 从官方 PDF 构建 2024/2025 完整卷 |
| `backend/scripts/fill_2017_2018_answers.py` | 为 2017/2018 填阅读/七选五/选词/完形答案 |
| `backend/scripts/validate_exam_bank.py` | 校验完整卷：题型覆盖、题号连续 1-71、选项/答案合法 |
| `research/_merge_force.py` | 把 `exam_full_zj.json` 强制合并进主库 |
| `research/_fix_pools.py` | 从 aipta 重新提取七选五/选词选项池（修复池损坏） |

## 5. 做题体验（前端）

- `backend/frontend/assets/practice.js`：
  - 七选五/选词填空 → `banked` 模式，渲染**选项池**（A-G / A-O 卡片），点击字母作答
  - 完形/阅读 → `passage` 整篇显示，当前空位 `.passage-blank.cur` 高亮
  - 支持**上一题/下一题**，答题后不自动跳转（看完解析再点「下一题」）
  - 反馈后选项正确/错误着色
- `backend/frontend/assets/app.css`：`.pool-grid` / `.pool-opt` / `.passage-blank` 样式
- 后端 `backend/app/core/practice.py`：`start_exam` 判定 `banked`（有 options 池）/`choice`/`selfcheck` 三种格式

## 6. 注意事项

- 只加浙江卷：用户明确「题库只加浙江省」。
- 答案来源需可信：2019-2025 有官方/机构解析背书；2017/2018 部分阅读答案为原文推导，若拿到更权威文档可替换（改 `fill_2017_2018_answers.py` 后重跑）。
- 每次改 `exam_bank.json` 后跑校验脚本，避免坏数据进前端。
- 前端 HTML 引用 JS 带版本号，改 JS 后需 bump（当前 `20260814cw`）。
