from pathlib import Path
from scripts.lib.config import load_config
from scripts.lib.paths import ep_name, series_dir, episode_dir


def test_ep_name_zero_pads():
    assert ep_name(1) == "ep01"
    assert ep_name(12) == "ep12"


def test_series_and_episode_dir():
    cfg = load_config("nope.json")
    s = series_dir(cfg, "demo", root="root")
    assert s == Path("root") / "series" / "demo"
    e = episode_dir(cfg, 3, "demo", root="root")
    assert e == Path("root") / "series" / "demo" / "episodes" / "ep03"
