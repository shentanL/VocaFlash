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
    for label in ("今日中心", "标准学习", "词汇图鉴", "能力工坊", "专项训练",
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


def test_workshop_css_accessibility_and_responsive_rules():
    css = (WS / "workshop.css").read_text(encoding="utf-8")
    for needle in ("prefers-reduced-motion", "data-ws-motion", "focus-visible",
                   "@media (max-width: 1199px)", "@media (max-width: 760px)",
                   ".ws-bnav", ".ws-sidebar", "--ws-page"):
        assert needle in css, f"missing CSS rule: {needle}"
