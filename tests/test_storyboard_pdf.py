import json
import pytest
from PIL import Image
from scripts.lib.config import load_config
from scripts.storyboard_pdf import build_storyboard


def test_build_storyboard_creates_pdf(tmp_path):
    edir = tmp_path / "ep01"
    (edir / "layouts3d").mkdir(parents=True)
    (edir / "backgrounds").mkdir(parents=True)
    Image.new("RGB", (400, 600), (180, 180, 220)).save(edir / "layouts3d" / "panel_001.png")
    Image.new("RGB", (400, 600), (200, 220, 180)).save(edir / "backgrounds" / "bg.png")
    panels = [{
        "id": "panel_001", "location": "lib", "camera": "wide",
        "action": "walks in", "dialogue": [{"speaker": "mira", "text": "hi"}],
        "layout3d": "layouts3d/panel_001.png", "background": "backgrounds/bg.png",
        "refs": ["refs/x.png"],
    }]
    (edir / "panels.json").write_text(json.dumps(panels), encoding="utf-8")
    out = build_storyboard(edir, config=load_config("nope.json"))
    assert out.exists()
    assert out.stat().st_size > 0


def test_build_storyboard_handles_empty_panels(tmp_path):
    edir = tmp_path / "ep02"
    edir.mkdir()
    (edir / "panels.json").write_text("[]", encoding="utf-8")
    out = build_storyboard(edir, config=load_config("nope.json"))
    assert out.exists()


def test_build_storyboard_wraps_very_long_text(tmp_path):
    edir = tmp_path / "ep05"
    edir.mkdir()
    long_thai = "ก" * 600  # no spaces — forces character-level wrapping + page overflow
    panels = [{"id": "p1", "action": long_thai,
               "dialogue": [{"speaker": "a", "text": "ข " * 200}]}]
    (edir / "panels.json").write_text(json.dumps(panels), encoding="utf-8")
    out = build_storyboard(edir, config=load_config("nope.json"))
    assert out.exists() and out.stat().st_size > 0


def test_build_storyboard_rejects_non_list(tmp_path):
    edir = tmp_path / "ep03"
    edir.mkdir()
    (edir / "panels.json").write_text('{"id": "x"}', encoding="utf-8")
    with pytest.raises(ValueError):
        build_storyboard(edir, config=load_config("nope.json"))


def test_build_storyboard_rejects_non_dict_entry(tmp_path):
    edir = tmp_path / "ep04"
    edir.mkdir()
    (edir / "panels.json").write_text('["oops"]', encoding="utf-8")
    with pytest.raises(ValueError):
        build_storyboard(edir, config=load_config("nope.json"))
