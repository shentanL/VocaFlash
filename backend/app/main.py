# -*- coding: utf-8 -*-
"""VocaFlash FastAPI 入口：ADHD 友好的英语单词背诵 + 发音练习后端。

启动: .venv/Scripts/python.exe -m uvicorn app.main:app --port 8300
端口注意: Windows Hyper-V 可能保留 8000/8100（Errno 13），用 8300。
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .db import VocabDB
from .core.countdown import ExamCountdownService
from .core.ai_tutor import AITutorService
from .core.ocr import OCRService
from .core.practice import PracticeService
from .core.wrongbank import WrongBankService
from .routers import (ability, ai, decks, exams, image_review, path as path_router,
                     phonetics, practice, speech, stats, study, tutorials,
                     vocab_features, words, wrongs, wt, palace, synonyms, phrases,
                     translate, today, weekly, pins)

DEFAULT_DB = str(Path(__file__).resolve().parent.parent / "vocabflash.db")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"


def _load_env():
    """加载 backend/.env（DEEPSEEK_API_KEY 等），不覆盖已有环境变量。"""
    import os
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip())


def create_app(db_path: str = DEFAULT_DB) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        _load_env()  # backend/.env（DEEPSEEK_API_KEY 等）
        db = VocabDB(db_path)
        # D-05：启动时自动做一致性备份（大库才触发，保留最近 5 份），失败不阻塞启动
        try:
            db.backup_database(db_path, tag="auto")
        except Exception:
            pass
        db.import_all_levels()
        app.state.db = db
        app.state.upload_dir = UPLOAD_DIR
        app.state.wrong_bank = WrongBankService(db, upload_dir=UPLOAD_DIR)
        app.state.countdown = ExamCountdownService(db)
        app.state.practice = PracticeService(wrong_bank=app.state.wrong_bank, db=db)
        app.state.ocr = OCRService()
        # 视觉大模型（智谱 GLM-4V-Flash，免费）：整图理解直接出结构化题目，失败自动回退
        try:
            from .core.vision_ocr import VisionOCR
            app.state.vision_ocr = VisionOCR()
        except Exception:
            app.state.vision_ocr = None
        app.state.ai_tutor = AITutorService()
        # 背景预热 OCR 引擎 + 词库缓存：首次拍照/首次打开词库不再等待
        import threading as _th
        _th.Thread(target=app.state.ocr.warm, daemon=True).start()
        def _warm_vocab():
            try:
                from .routers.decks import warm_deck_cache
                from .routers.words import _collected_all_cached
                from .routers.stats import due_overview_data
                warm_deck_cache(db)
                _collected_all_cached(db)
                due_overview_data(db)
            except Exception:
                pass
        _th.Thread(target=_warm_vocab, daemon=True).start()
        # 真题考频惰性预热：首次调用查词/生词 API 时后台算一次（见 routers/words._ensure_exam_freq），
        # 不在此处预热，避免与测试临时库的写锁竞争拖慢测试。
        yield
        db.close()

    app = FastAPI(title="VocaFlash API", version="0.1.0", lifespan=lifespan)
    ALLOWED_ORIGINS = ["http://127.0.0.1:8301", "http://localhost:8301"]
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "testserver"],
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def origin_guard(request, call_next):
        # D-02：拒绝来自未知 Origin 的写请求（配合 CORS 白名单和 Host 校验）
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            if origin and origin not in ALLOWED_ORIGINS:
                return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
        return await call_next(request)

    # 前端静态资源禁用缓存：保证 JS/CSS 修改后刷新即可生效（避免旧代码 BUG）
    @app.middleware("http")
    async def no_cache_frontend_assets(request, call_next):
        response = await call_next(request)
        ctype = response.headers.get("content-type", "")
        # 静态资源 + HTML 页面一律禁止缓存：改完前端代码，用户刷新必拿新版（杜绝旧 JS 复现旧 BUG）
        if request.url.path.startswith("/static/") or ctype.startswith("text/html"):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response

    app.include_router(words.router)
    app.include_router(decks.router)
    app.include_router(study.router)
    app.include_router(image_review.router)   # 配图人工审核
    app.include_router(speech.router)
    app.include_router(phonetics.router)
    app.include_router(practice.router)
    app.include_router(exams.router)
    app.include_router(wrongs.router)
    app.include_router(tutorials.router)
    app.include_router(tutorials.ls_router)
    app.include_router(ai.router)
    app.include_router(stats.router)
    app.include_router(vocab_features.router)
    app.include_router(path_router.router)
    app.include_router(wt.router)
    app.include_router(palace.router)
    app.include_router(synonyms.router)
    app.include_router(phrases.router)
    app.include_router(translate.router)
    app.include_router(ability.router)
    app.include_router(today.router)
    app.include_router(weekly.router)
    app.include_router(pins.router)

    # 每周测评逾期锁：后端权威拦截正常学习 API（测评/历史/健康/统计仍可访问）
    @app.middleware("http")
    async def weekly_lock_guard(request, call_next):
        path = request.url.path or ""
        blocked = ("/api/sessions", "/api/study", "/api/today",
                   "/api/palace", "/api/translate", "/api/phrase/review",
                   "/api/phrase/done", "/api/ability/train", "/api/ability/answer",
                   "/api/ability/delayed/answer", "/api/reading/answer",
                   "/api/synonym/done", "/api/rhythm/bedtime/done",
                   "/api/rhythm/morning/done")
        # 练习只锁「开练/作答」写操作；分类、状态、试卷列表等只读接口必须可加载，
        # 否则周测锁定期练习页会整页显示“加载失败”。
        practice_write = (
            path.startswith("/api/practice")
            and ("/session" in path or "/answer" in path or path.startswith("/api/practice/timing"))
        )
        is_write = request.method not in ("GET", "HEAD", "OPTIONS")
        wrong_answer_write = (path.startswith("/api/wrongs/") and path.endswith("/answer")
                              and request.method not in ("GET", "HEAD", "OPTIONS"))
        grammar_write = path.startswith("/api/grammar/tutorials") and is_write
        path_diag_write = path.startswith("/api/path/diagnostic/result") and is_write
        if (request.method != "OPTIONS" and (any(path.startswith(b) for b in blocked)
                or practice_write or wrong_answer_write or grammar_write or path_diag_write)
                and not path.startswith("/api/weekly")):
            try:
                from .core.weekly import WeeklyAssessmentService
                st = WeeklyAssessmentService(app.state.db).status()
                if st.get("locked"):
                    return JSONResponse(status_code=423, content={
                        "detail": "每周测评已逾期，请先完成每周测评",
                        "locked": True, "weekly": st})
            except Exception:
                # 锁状态无法计算时：学习写操作 fail-closed，读操作保持可用
                if is_write:
                    return JSONResponse(status_code=503, content={
                        "detail": "每周测评锁定状态暂不可用，请稍后重试"})
        return await call_next(request)

    # 前端测试台（发音/会话/词库联调）
    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
        @app.get("/test")
        def test_page():
            return FileResponse(str(FRONTEND_DIR / "test.html"))

        # 产品级学习界面（ADHD 友好 · 多页面，静态资源走 /static）
        @app.get("/")
        def index_page():
            return FileResponse(str(FRONTEND_DIR / "index.html"))

        for _p in ("study", "practice", "tutorials", "vocab", "wrongs", "pronounce", "essay", "history", "weekly", "ability"):
            def _page(_p=_p):
                return FileResponse(str(FRONTEND_DIR / (_p + ".html")))
            _page.__name__ = "page_" + _p
            app.get("/" + _p)(_page)

        # 配图人工审核页
        @app.get("/image-review")
        def image_review_page():
            return FileResponse(str(FRONTEND_DIR / "image_review.html"))

    # 错题照片静态服务
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

    # 单词配图(2026-11): Pixabay 图片落盘在 backend/static/wordimg
    WORDIMG_DIR = Path(__file__).resolve().parent.parent / "static" / "wordimg"
    WORDIMG_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/wordimg", StaticFiles(directory=str(WORDIMG_DIR)), name="wordimg")

    @app.get("/api/health")
    def health():
        db = app.state.db
        decks = db.list_decks()
        return {"status": "ok", "decks": len(decks),
                "words": sum(d["total_words"] for d in decks),
                "learned": db.learned_count()}

    # 防呆：Markdown 粗体标记 ** 被复制进地址栏时自动纠错（如 /tutorials** → /tutorials）
    @app.api_route("/{full_path:path}", methods=["GET"])
    def clean_markdown_path(full_path: str):
        if full_path.endswith("**") or full_path.endswith("*"):
            clean = full_path.rstrip("*")
            if clean == "":
                clean = ""
            return RedirectResponse("/" + clean, status_code=302)
        raise HTTPException(404, "Not Found")

    return app


app = create_app()
