"""Reference-locked standard flashcard layout checks (2027-01-01)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONT = ROOT / "frontend"
STUDY = (FRONT / "assets" / "study.js").read_text(encoding="utf-8")
CSS = (FRONT / "assets" / "study-studio.css").read_text(encoding="utf-8")
DB = (ROOT / "app" / "db.py").read_text(encoding="utf-8")


def test_reference_card_structure_and_labels():
    for cls in ("ss-study-head", "ss-progress-row", "ss-workspace", "ss-wordcard",
                "ss-card-left", "ss-card-right", "ss-img-box", "ss-img-ph",
                "ss-side-btn", "ss-queue-source", "ss-queue-toggle"):
        assert cls in STUDY, cls
    for label in ("未能想起", "模糊想起", "正常想起", "已掌握", "词卡详情", "收藏", "暂无配图", "词库来源"):
        assert label in STUDY, label
    # four rating buttons keep original backend quality values
    for q in ('data-q="1"', 'data-q="2"', 'data-q="4"', 'data-q="5"'):
        assert q in STUDY, q
    assert "word-line" in STUDY and "ss-pos" in STUDY and "ss-phon-line" in STUDY


def test_fixed_image_geometry_and_original_image_source():
    assert "aspect-ratio: 4 / 3" in CSS
    assert "width: 190px" in CSS and "object-fit: contain" in CSS and "object-position: center" in CSS
    assert "ss-img-box img" in CSS and "ss-img-ph" in CSS
    # no mascot fallback inside the active word card image box
    assert "mascot-avatar.png" not in STUDY.split("function imgPanelHtml", 1)[1].split("function renderSidePanel", 1)[0]
    assert "c.image_url || c.front_image_url" in STUDY or "(c && (c.image_url || c.front_image_url))" in STUDY
    assert "noimg" in STUDY and "this.parentNode.classList.add" in STUDY and "this.remove()" in STUDY


def test_card_geometry_is_fixed_both_states():
    assert ".study-focus-page .fc.ss-wordcard" in CSS
    assert "height: 430px !important" in CSS
    assert "grid-template-columns: minmax(0, 62%) minmax(0, 38%)" in CSS
    assert ".rate-row.hidden-row { display: grid !important;" in CSS
    assert "transform: none !important" in CSS


def test_business_logic_preserved_in_study_card():
    for fn in ("function showCard", "function flip", "function answer", "function listen",
               "function updateProgress", "function sizeCard", "function openWordCard"):
        if fn == "function openWordCard":
            assert "openWordCard" in STUDY
        else:
            assert fn in STUDY, fn
    assert "/api/words/collect" in STUDY
    assert "/api/words/lookup?word=" in STUDY
    # backend lookup exposes real image_url for post-flip review image restore
    assert "COALESCE(w.image_url, '')" in DB and '"image_url": r[7] or ""' in DB


def test_qa_fixture_uses_real_abandon_record_and_image():
    fixture = FRONT / "qa" / "study-card-fixture.html"
    assert fixture.exists()
    html = fixture.read_text(encoding="utf-8")
    assert "abandon" in html and "/wordimg/35320.jpg" in html
    assert "state=front" not in html  # state is read from query string, not hardcoded per copy
    assert "qaBar" in html
