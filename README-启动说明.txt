VocaFlash 完整可运行版
======================
已包含：全部源码 + .venv 虚拟环境 + 词库/题库 + 你的学习进度(db) +
TTS音频缓存 + 错题图片 + 下载缓存/日志/备份等全部文件。
（早期「美漫例句视频」功能已下线，相关素材/台词库不再需要。）

【直接启动】（.venv 已内置，无需重建）
  1. 双击或命令行执行：
     backend\.venv\Scripts\python -m uvicorn app.main:app --port 8300
     （需先 cd 到 backend）
  2. 浏览器打开 http://127.0.0.1:8300/

  若 .venv 在当前机器报错(如 Python 路径变了)，按精简版 README 重建：
  python -m venv .venv  &&  .\.venv\Scripts\pip install -r requirements.txt

（可选）AI 讲解：backend\.env.example 复制为 .env，填入 DEEPSEEK_API_KEY。
