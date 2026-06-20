from scripts.lib.config import load_config
from scripts.new_series import create_series
from scripts.new_episode import create_episode


def test_create_episode_builds_tree(tmp_path):
    cfg = load_config("nope.json")
    create_series("demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    edir = create_episode(1, slug="demo", root=tmp_path, config=cfg, templates_dir=tmp_path / "no_templates")
    assert edir.name == "ep01"
    assert (edir / "layouts3d").is_dir()
    assert (edir / "backgrounds").is_dir()
    assert (edir / "output" / "art").is_dir()
    assert (edir / "panels.json").read_text(encoding="utf-8").strip() == "[]"
    idx = (tmp_path / "series" / "demo" / "episodes.md").read_text(encoding="utf-8")
    assert "ep01" in idx
