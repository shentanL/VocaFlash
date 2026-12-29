# 教程 ↔ Obsidian 笔记链接

维护文件：`backend/app/data/tutorial_obsidian_notes.json`

- `vault`: Obsidian 库名（当前 `学无止境`，对应 `D:\学无止境`）
- `notes_dir`: 库内笔记文件夹（当前 `专升本英语`）
- `mapping`: 教程 id → 笔记名（不含 `.md`）；可映射多篇

后端 `app/routers/tutorials.py` 会在以下 API 返回 `obsidian_notes`：
- `GET /api/grammar/tutorials`（目录）
- `GET /api/grammar/tutorials/{id}`
- `GET /api/grammar/tutorials/{id}/lesson`（教程详情页）

每项结构：
```json
{"name": "09-介词", "path": "专升本英语/09-介词.md",
 "uri": "obsidian://open?vault=学无止境&file=专升本英语%2F09-介词"}
```

前端入口：
- 教程目录卡片：标题下方/元信息行「笔记」小徽章（点击只打开 Obsidian，不误进教程）
- 教程详情页：标题下「Obsidian 笔记」行，列出该教程全部关联笔记

如 Obsidian 的库名或文件夹改名，只需改 `tutorial_obsidian_notes.json` 后重启服务。当前映射覆盖全部 28 篇教程、20 篇语法笔记（`00-语法地图` 为索引，不直接绑定）。
