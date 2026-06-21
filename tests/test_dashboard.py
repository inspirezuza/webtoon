from scripts.lib.config import load_config
from scripts.new_series import create_series
from scripts.new_episode import create_episode
from scripts.dashboard import build_dashboard, _logline, _series_title


def test_logline_and_title_parse():
    concept = (
        "# Series Concept\n\n"
        "- **ชื่อชั่วคราว:** *แซฟเฟียร์: ทายาทผู้ถอนเงา* (working title)\n\n"
        "- **Logline:**\n  ในอาณาจักรหนึ่ง นางเอกมีพลังถอน และถูกตามล่า\n\n"
        "- **แนว:** แฟนตาซี\n"
    )
    assert _series_title(concept, "slug") == "แซฟเฟียร์: ทายาทผู้ถอนเงา"
    assert "นางเอกมีพลังถอน" in _logline(concept)
    assert "แนว" not in _logline(concept)  # stops before next bullet


def test_build_dashboard_lists_series_and_episodes(tmp_path):
    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    sdir = tmp_path / "series" / "demo"
    (sdir / "00_concept.md").write_text(
        "# Series Concept\n- **ชื่อชั่วคราว:** *เรื่องเดโม*\n- **Logline:**\n  ทดสอบโลกไลน์\n",
        encoding="utf-8",
    )
    (sdir / "review.html").write_text("<html>bible</html>", encoding="utf-8")
    create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    # one episode with a review, one without
    (sdir / "episodes" / "ep01" / "output").mkdir(parents=True, exist_ok=True)
    (sdir / "episodes" / "ep01" / "output" / "review.html").write_text("<html>ep1</html>", encoding="utf-8")
    create_episode(2, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")

    out = build_dashboard(root=tmp_path, config=cfg)
    assert out.name == "index.html"
    doc = out.read_text(encoding="utf-8")
    assert "เรื่องเดโม" in doc
    assert "ทดสอบโลกไลน์" in doc
    # relative links (work on Pages + locally), not absolute
    assert "series/demo/review.html" in doc
    assert "series/demo/episodes/ep01/output/review.html" in doc
    assert "http://" not in doc and "https://" not in doc
    assert "2 ตอน" in doc


def test_dashboard_shows_cover_and_progress(tmp_path):
    from PIL import Image

    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    edir = tmp_path / "series" / "demo" / "episodes" / "ep01"
    (edir / "01_story.md").write_text("# ep01\n\nเรื่อง\n", encoding="utf-8")
    (edir / "panels.json").write_text('[{"id":"p01"}]', encoding="utf-8")
    (edir / "layouts3d").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (12, 8), (40, 60, 120)).save(edir / "layouts3d" / "p01.png")

    out = build_dashboard(root=tmp_path, config=cfg)
    doc = out.read_text(encoding="utf-8")
    # cover thumbnail embedded + progress pips with at least one done (green)
    assert 'class="cov"' in doc and "data:image/jpeg;base64," in doc
    assert 'class="pip' in doc and "pip on" in doc
