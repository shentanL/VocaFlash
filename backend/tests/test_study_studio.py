"""Static regression checks for the Study Studio subsystem redesign (2027-01-01)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONT = ROOT / "frontend"
ASSETS = FRONT / "assets"
STUDY = (ASSETS / "study.js").read_text(encoding="utf-8")
CSS = (ASSETS / "study-studio.css").read_text(encoding="utf-8")
HTML = (FRONT / "study.html").read_text(encoding="utf-8")


def test_scoped_stylesheet_only_on_study_page():
    assert "study-studio.css" in HTML
    for html in FRONT.glob("*.html"):
        if html.name == "study.html":
            continue
        assert "study-studio.css" not in html.read_text(encoding="utf-8"), html.name
    assert ".study-studio-page" in CSS and ".study-focus-page" in CSS


def test_entry_preserves_required_handles_and_groups_modes():
    for el_id in ("studyOverview", "pendingZone", "rhythmCard", "day21Card", "deckTitle",
                  "deckHint", "deckLine", "deckChips", "modeNormal", "modeSpell",
                  "modeBedtime", "modeTranslate", "modePhrase", "modeBattle",
                  "spellModeChips", "phrMini", "modeNormalCard"):
        assert 'id="' + el_id + '"' in STUDY, el_id
    for label in ("STUDY STUDIO", "核心学习", "语言应用", "巩固与挑战", "今日安排", "开始学习"):
        assert label in STUDY, label
    assert "study-studio-page" in STUDY and "study-focus-page" in STUDY


def test_existing_learning_logic_calls_preserved():
    for fn in ("function renderEntry", "function renderSession", "function renderSpellSession",
               "function renderTranslate", "function renderPhrase", "function battleSetup",
               "function renderCampaignMap", "function renderBattleLevel", "function finishBattleRun",
               "function renderCelebrate", "function finishTranslate"):
        assert fn in STUDY, fn
    for ep in ("/api/sessions/start", "/api/sessions/pending", "/api/translate/stats",
               "/api/rhythm/today", "/api/phrase/stats", "/api/stats/due"):
        assert ep in STUDY, ep


def test_study_shortcuts_and_safe_exit():
    assert 'confirmExitStudy' in STUDY
    assert 'data-a="resume">继续学习' in STUDY and 'data-a="exit">退出' in STUDY
    assert 'e.key === " " || e.code === "Space"' in STUDY
    assert 'e.key >= "1" && e.key <= "4"' in STUDY
    assert 'e.key === "l" || e.key === "L"' in STUDY
    assert 'e.key === "Escape"' in STUDY
    assert "ssQueueToggle" in STUDY and "ss-queue-toggle" in CSS
    assert "study-bedtime" in STUDY and ".study-bedtime" in CSS


def test_vocab_original_image_and_no_mascot_substitute_in_study():
    assert "function imgPanelHtml" in STUDY and "暂无配图" in STUDY
    assert "c.image_url || c.front_image_url" in STUDY
    assert "fc-noimg fc-art" not in STUDY  # reference-locked card uses neutral 暂无配图 placeholder, not mascot art
    assert "flip()" in STUDY and "answer(" in STUDY
