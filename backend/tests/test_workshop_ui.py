"""Static regression checks for the Cartoon Mechanical Workshop UI (Blueprint v1.0)."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
FRONT = ROOT / "frontend"
ASSETS = FRONT / "assets"
WS = ASSETS / "workshop"


def test_workshop_assets_exist():
    for name in ("workshop.css", "workshop.js", "mascot-main.svg", "mascot-avatar.svg",
                 "workshop-bg.svg", "arena-banner.svg"):
        p = WS / name
        assert p.exists(), f"missing workshop asset: {name}"
        assert p.stat().st_size > 500


def test_all_pages_load_workshop_after_island_bg():
    for html in sorted(FRONT.glob("*.html")):
        text = html.read_text(encoding="utf-8")
        island_css = text.find("island-background/island-bg.css")
        ws_css = text.find("workshop/workshop.css")
        island_js = text.find("island-background/island-bg.js")
        ws_js = text.find("workshop/workshop.js")
        assert island_css >= 0 and ws_css > island_css, f"{html.name}: workshop.css must load after island-bg.css"
        assert island_js >= 0 and ws_js > island_js, f"{html.name}: workshop.js must load after island-bg.js"
        assert "workshop.css?v=" in text and "workshop.js?v=" in text


def test_default_theme_and_blueprint_nav():
    app = (ASSETS / "app.js").read_text(encoding="utf-8")
    m = re.search(r"const THEMES = \[(.*?)\];", app, re.S)
    assert m is not None
    themes = m.group(1)
    assert themes.strip().startswith('{ key: "workshop"'), "workshop must be the first/default theme"
    for label in ("首页", "标准学习", "词汇图鉴", "能力工坊", "专项训练",
                  "语法教程", "作文工作台", "每周竞技场", "错题档案", "学习记录"):
        assert label in app, f"missing nav label: {label}"
    assert "ws-sidebar" in app and "ws-bnav" in app and "ws-more-sheet" in app


def test_home_uses_real_apis_and_blueprint_sections():
    js = (ASSETS / "index.js").read_text(encoding="utf-8")
    for ep in ("/api/ability/summary", "/api/today/plan", "/api/weekly/status",
               "/api/stats/overview", "/api/stats/due", "/api/stats/level"):
        assert ep in js, f"home must read {ep}"
    for cls in ("ws-welcome", "ws-progress", "ws-mascot", "ws-tasks",
                "ws-abilities", "ws-achieve", "ws-todo", "ws-arena"):
        assert cls in js, f"missing home section {cls}"
    assert "数据积累中" in js
    # sample numbers from the reference image must not be hardcoded as data
    assert "Lv.12" not in js and "1280" not in js


def test_generated_art_assets_exist_and_are_used():
    art = ASSETS / "art"
    for rel in ("mascot/mascot-driver.png", "mascot/mascot-avatar.png",
                "backgrounds/bg-home-workshop.webp", "backgrounds/bg-vocab-library.webp",
                "backgrounds/bg-study-room.webp", "backgrounds/bg-weekly-arena.webp",
                "backgrounds/bg-weekly-result.webp", "illustrations/ability-workshop.png",
                "illustrations/practice-workshop.png", "illustrations/achievement-hall.png",
                "illustrations/wrongs-archive.png", "empty-states/empty-words.png",
                "empty-states/empty-history.png", "branding/vocaflash-logo.svg",
                "decorations/workshop-decoration-sheet.png",
                "decorations/achievement-badge-sheet.png"):
        p = art / rel
        assert p.exists() and p.stat().st_size > 1000, f"missing generated art asset: {rel}"
    idx = (ASSETS / "index.js").read_text(encoding="utf-8")
    assert "/static/assets/art/mascot/mascot-driver.png" in idx
    wsjs = (WS / "workshop.js").read_text(encoding="utf-8")
    assert "/static/assets/art/backgrounds/bg-home-workshop.webp" in wsjs
    css = (WS / "workshop.css").read_text(encoding="utf-8")
    assert "repeat(4, minmax(0, 1fr))" in css and ".ws-study-queue" in css
    assert "fc-noimg.fc-art" in css and "bg-weekly-arena.webp" in css
    study = (ASSETS / "study.js").read_text(encoding="utf-8")
    assert "/static/assets/art/mascot/mascot-avatar.png" in study and "ws-study-queue" in study
    vocab = (ASSETS / "vocab.js").read_text(encoding="utf-8")
    assert "w.image_url" in vocab and "/static/wordimg/" not in vocab and "THUMB_FALLBACKS" not in vocab
    # V2 P1 pages
    assert (FRONT / "ability.html").exists()
    main_py = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert '"ability"' in main_py and "ability.html" not in main_py  # routed via page loop
    assert 'href: "/ability"' in (ASSETS / "app.js").read_text(encoding="utf-8")
    ab = (ASSETS / "ability.js").read_text(encoding="utf-8")
    assert "/api/ability/summary" in ab and "/api/ability/weak" in ab and "数据积累中" in ab
    hist = (ASSETS / "history.js").read_text(encoding="utf-8")
    assert "学习日历" in hist and "hist-cell" in hist and "/api/stats/daily" in hist
    prac = (ASSETS / "practice.js").read_text(encoding="utf-8")
    assert "训练大厅" in prac and "ph-grid" in prac and "renderHall" in prac
    week = (ASSETS / "weekly.js").read_text(encoding="utf-8")
    assert "weekly-hero" in week and "heroCta" in week
    wr = (ASSETS / "wrongs.js").read_text(encoding="utf-8")
    assert "wc-summary" in wr and "wc-detail" in wr
    # distinct mascot poses (no identical SHA-256)
    import hashlib
    shas = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (art / "mascot").glob("*.png")}
    assert len(set(shas.values())) == len(shas), "mascot poses must not be byte-identical"


def test_workshop_css_accessibility_and_responsive_rules():
    css = (WS / "workshop.css").read_text(encoding="utf-8")
    for needle in ("prefers-reduced-motion", "data-ws-motion", "focus-visible",
                   "@media (max-width: 1199px)", "@media (max-width: 760px)",
                   ".ws-bnav", ".ws-sidebar", "--ws-page"):
        assert needle in css, f"missing CSS rule: {needle}"
