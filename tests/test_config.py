import json
from scripts.lib.config import load_config, DEFAULTS


def test_load_config_returns_defaults_when_missing(tmp_path):
    cfg = load_config(tmp_path / "nope.json")
    assert cfg["language"]["prompt"] == "en"
    assert cfg["paths"]["series_root"] == "series"


def test_load_config_deep_merges_overrides(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"series_slug": "x", "language": {"prompt": "ja"}}), encoding="utf-8")
    cfg = load_config(p)
    assert cfg["series_slug"] == "x"
    assert cfg["language"]["prompt"] == "ja"
    assert cfg["language"]["narrative"] == DEFAULTS["language"]["narrative"]
