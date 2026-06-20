import json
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
