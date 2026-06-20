from scripts.lib.config import load_config
from scripts.lib.fonts import thai_font_path, load_font


def test_thai_font_path_from_config():
    cfg = load_config("nope.json")
    assert str(thai_font_path(cfg)).endswith("NotoSansThai-Regular.ttf")


def test_load_font_falls_back_when_missing(tmp_path):
    cfg = load_config("nope.json")
    cfg["fonts"]["thai"] = str(tmp_path / "absent.ttf")
    font = load_font(cfg, 20)
    assert font is not None  # PIL default font when file absent
